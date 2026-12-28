"""
Run in Maya's Python Script Editor with an existing bind skeleton in the scene. The skeleton must contain shoulder, arm, elbow, and wrist joints for each side you build.
"""
import maya.cmds as cmds
import maya.api.OpenMaya as om

SOURCE_NAMES = {
    "shoulder": "shoulder",
    "arm": "arm",
    "elbow": "elbow",
    "wrist": "wrist",
}

SIDES = ("L", "R")
FK_IK_ATTRIBUTE = "fk2ik"
ARM_PARTS = ("arm", "elbow", "wrist")


def node_name(side, part, role):
    return "{}_{}_{}".format(side, part, role)


def source_joint(side, part):
    return "{}_{}".format(side, SOURCE_NAMES[part])


def generated_name(side, role):
    return "{}_arm_{}".format(side, role)


def shoulder_control_name(side):
    return "{}_shoulder_CTRL".format(side)


def find_shoulder_control(side):
    """Find the shoulder control using the standard naming convention."""
    control = shoulder_control_name(side)
    return control if cmds.objExists(control) else None


def require_nodes(names):
    missing = [name for name in names if not cmds.objExists(name)]
    if missing:
        raise RuntimeError("Required scene nodes are missing: {}".format(", ".join(missing)))


def require_source_joints(side):
    require_nodes([source_joint(side, part) for part in ("shoulder",) + ARM_PARTS])


def ensure_names_free(names):
    collisions = [name for name in names if cmds.objExists(name)]
    if collisions:
        raise RuntimeError(
            "These output nodes already exist: {}. Use a clean scene or remove "
            "the previous generated rig before rebuilding.".format(", ".join(collisions))
        )

# 对齐控制器和建立 Zero Group

def align_by_temporary_constraints(driver, driven):
    point_cns = cmds.pointConstraint(driver, driven, maintainOffset=False)[0]
    orient_cns = cmds.orientConstraint(driver, driven, maintainOffset=False)[0]
    cmds.delete(point_cns, orient_cns)

def make_zeroed_control(side, part, role, target, radius=8.0,
                        normal=(1, 0, 0)):
    """Create a NURBS circle and a joint-aligned null/zero group."""
    role_prefix = role + "_" if role else ""
    ctrl_name = node_name(side, part, role_prefix + "CTRL")
    zero_name = node_name(side, part, role_prefix + "ZERO")
    ensure_names_free([ctrl_name, zero_name])

    ctrl = cmds.circle(
        name=ctrl_name,
        normal=normal,
        radius=radius,
        constructionHistory=False
    )[0]
    align_by_temporary_constraints(target, ctrl)

    zero = cmds.group(empty=True, name=zero_name)
    align_by_temporary_constraints(target, zero)
    cmds.parent(ctrl, zero, absolute=True)
    return ctrl, zero

# shoulder control,  reuse it if it exists, otherwise create a new one.

def make_shoulder_control(side, radius=12.0):
    """Reuse the scene's shoulder control or create one on the bind shoulder."""
    existing = find_shoulder_control(side)
    if existing:
        return existing, None

    ctrl, zero = make_zeroed_control(
        side, "shoulder", "", source_joint(side, "shoulder"),
        radius=radius, normal=(1, 0, 0)
    )

    cmds.orientConstraint(
        ctrl,
        source_joint(side, "shoulder"),
        maintainOffset=False,
        name=node_name(side, "shoulder", "ORIENT_CNS")
    )
    return ctrl, zero


def output_names_step1(side, modes=("IK", "FK")):
    names = []
    for mode in modes:
        names.extend(node_name(side, part, mode + "_JNT") for part in ARM_PARTS)
        names.append(generated_name(side, mode + "_JOINTS_GRP"))
    names.extend(node_name(side, part, "IKFK_ORIENT_CNS") for part in ARM_PARTS)
    return names

def output_names_step2(side):
    names = [generated_name(side, "CONTROLS_GRP")]
    names.extend(node_name(side, part, "FK_CTRL") for part in ARM_PARTS)
    names.extend(node_name(side, part, "FK_ZERO") for part in ARM_PARTS)
    names.extend(node_name(side, part, "FK_CTRL_ORIENT_CNS") for part in ARM_PARTS)
    names.extend([
        node_name(side, "shoulder", "CTRL"),
        node_name(side, "shoulder", "ZERO"),
        node_name(side, "shoulder", "ORIENT_CNS"),
    ])
    if find_shoulder_control(side):
        names = [n for n in names if n not in (
            node_name(side, "shoulder", "CTRL"),
            node_name(side, "shoulder", "ZERO"),
            node_name(side, "shoulder", "ORIENT_CNS"),
        )]
    return names

def output_names_step3(side, stretchy=False):
    names = [
        node_name(side, "arm", "IK_HANDLE"),
        node_name(side, "arm", "IK_EFFECTOR"),
        node_name(side, "arm", "IK_HANDLE_PARENT_CNS"),
        node_name(side, "arm", "PV_CTRL"),
        node_name(side, "arm", "PV_ZERO"),
        node_name(side, "arm", "PV_CNS"),
        node_name(side, "wrist", "IK_CTRL"),
        node_name(side, "wrist", "IK_ZERO"),
    ]
    control_group = generated_name(side, "CONTROLS_GRP")
    if not cmds.objExists(control_group):
        names.append(control_group)
    if stretchy:
        names.extend([
            node_name(side, "arm", "STRETCH_START_LOC"),
            node_name(side, "arm", "STRETCH_END_LOC"),
            node_name(side, "arm", "STRETCH_DB"),
            node_name(side, "arm", "STRETCH_CONDITION"),
            node_name(side, "arm", "STRETCH_MD"),
            node_name(side, "arm", "VOLUME_MD"),
            node_name(side, "arm", "BIND_STRETCH_BLEND"),
        ])
    return names

def output_names_step4(side, add_wrist_orientation):
    names = []
    if add_wrist_orientation:
        names.append(node_name(side, "wrist", "IK_WRIST_ORIENT_CNS"))
    return names

def duplicate_arm_chain(side, mode, joint_group):
    """Duplicate arm/elbow/wrist joints only, excluding twist-joint children."""
    duplicates = {}
    parent = None
    for part in ARM_PARTS:
        dup_name = node_name(side, part, mode + "_JNT")
        dup = cmds.duplicate(
            source_joint(side, part),
            parentOnly=True,
            name=dup_name
        )[0]
        if parent is None:
            cmds.parent(dup, joint_group, absolute=True)
        else:
            cmds.parent(dup, parent, absolute=True)
        duplicates[part] = dup
        parent = dup
    return duplicates


def build_joint_chains(side, modes=("IK", "FK")):
    """Step 1: build the selected IK/FK chains and constrain the bind joints."""
    if not modes:
        raise RuntimeError("Choose IK, FK, or both chains")
    require_source_joints(side)
    ensure_names_free(output_names_step1(side, modes))

    result = {}
    for mode in modes:
        group = cmds.group(
            empty=True,
            name=generated_name(side, mode + "_JOINTS_GRP")
        )
        cmds.parent(group, source_joint(side, "shoulder"), absolute=True)
        result[mode] = duplicate_arm_chain(side, mode, group)

    # Both targets are used in dual mode; a single target drives the bind chain in single mode.
    for part in ARM_PARTS:
        targets = [node_name(side, part, mode + "_JNT") for mode in modes]
        constraint = cmds.orientConstraint(
            *(targets + [source_joint(side, part)]),
            maintainOffset=False,
            name=node_name(side, part, "IKFK_ORIENT_CNS")
        )[0]
        if len(modes) == 2:
            aliases = cmds.orientConstraint(constraint, query=True, weightAliasList=True)
            # Temporary inspection state: both duplicate chains influence the bind joint.
            cmds.setAttr(constraint + "." + aliases[0], 0.5)
            cmds.setAttr(constraint + "." + aliases[1], 0.5)

    print("{}: {} chain(s) and bind-joint orient constraints created".format(side, "/".join(modes)))
    return result


def build_fk_controls(side, fk_radius=8.0, shoulder_radius=12.0):
    """Step 2: align FK controls and zeros, constrain joints, build hierarchy."""
    require_nodes([node_name(side, part, "FK_JNT") for part in ARM_PARTS])
    ensure_names_free(output_names_step2(side))

    shoulder_ctrl, _shoulder_zero = make_shoulder_control(side, radius=shoulder_radius)
    control_group = cmds.group(
        empty=True,
        name=generated_name(side, "CONTROLS_GRP")
    )
    align_by_temporary_constraints(shoulder_ctrl, control_group)
    cmds.parent(control_group, shoulder_ctrl, absolute=True)

    controls = {}
    zero_groups = {}
    for part in ARM_PARTS:
        controls[part], zero_groups[part] = make_zeroed_control(
            side,
            part,
            "FK",
            node_name(side, part, "FK_JNT"),
            radius=fk_radius,
            normal=(1, 0, 0)
        )
        cmds.orientConstraint(
            controls[part],
            node_name(side, part, "FK_JNT"),
            maintainOffset=False,
            name=node_name(side, part, "FK_CTRL_ORIENT_CNS")
        )

    # shoulder -> arm -> elbow -> wrist control hierarchy.
    cmds.parent(zero_groups["arm"], control_group, absolute=True)
    cmds.parent(zero_groups["elbow"], controls["arm"], absolute=True)
    cmds.parent(zero_groups["wrist"], controls["elbow"], absolute=True)

    for part in ARM_PARTS:
        lock_hide_channels(controls[part], ("tx", "ty", "tz", "sx", "sy", "sz"))

    print("{}: FK controls, temporary alignment constraints and hierarchy created".format(side))
    return controls, zero_groups, shoulder_ctrl


# Maya API vectors keep the Pole Vector projection math compact.
def as_vector(values):
    return om.MVector(values[0], values[1], values[2])


def unit_vector(vector):
    if vector.length() < 1e-8:
        return None
    return vector.normal()


def world_position(node):
    return cmds.xform(node, query=True, worldSpace=True, translation=True)


def calculate_pole_position(side, distance_scale=1.5):
    # Read bind positions before creating the IK handle; solver initialization
    # can move the duplicate IK chain.
    arm = as_vector(world_position(source_joint(side, "arm")))
    elbow = as_vector(world_position(source_joint(side, "elbow")))
    wrist = as_vector(world_position(source_joint(side, "wrist")))

    arm_to_wrist = wrist - arm
    arm_to_elbow = elbow - arm
    denominator = arm_to_wrist * arm_to_wrist
    if denominator < 1e-8:
        raise RuntimeError("Arm and wrist are too close to place a Pole Vector control")

    projected_elbow = arm + arm_to_wrist * ((arm_to_elbow * arm_to_wrist) / denominator)
    bend_direction = unit_vector(elbow - projected_elbow)

    # Preserve stable fallbacks for nearly straight arms and degenerate axes.
    if bend_direction is None:
        bend_direction = unit_vector(arm_to_wrist ^ om.MVector(0, 0, 1))
        if bend_direction is None:
            bend_direction = unit_vector(arm_to_wrist ^ om.MVector(0, 1, 0))
        if bend_direction is None:
            bend_direction = om.MVector(1, 0, 0)

    upper_arm_length = (elbow - arm).length()
    pole = elbow + bend_direction * (max(upper_arm_length, 1.0) * distance_scale)
    return [pole.x, pole.y, pole.z]


def build_ik_controls(side, ik_radius=12.0, stretchy=False, use_switch=False):
    """Step 3: create IK handle, wrist control and triangular Pole Vector control."""
    require_nodes([node_name(side, part, "IK_JNT") for part in ARM_PARTS])
    ensure_names_free(output_names_step3(side, stretchy))
    rest_positions = [world_position(node_name(side, part, "IK_JNT")) for part in ("arm", "elbow", "wrist")]
    arm_pos = as_vector(rest_positions[0])
    elbow_pos = as_vector(rest_positions[1])
    wrist_pos = as_vector(rest_positions[2])
    rest_length = (elbow_pos - arm_pos).length() + (wrist_pos - elbow_pos).length()
    if rest_length < 1e-8:
        raise RuntimeError("Cannot build stretchy IK: rest arm length is zero")
    control_group = generated_name(side, "CONTROLS_GRP")
    if not cmds.objExists(control_group):
        control_group = cmds.group(empty=True, name=control_group)
        cmds.parent(control_group, source_joint(side, "shoulder"), absolute=True)
    pole_position = calculate_pole_position(side)

    handle, effector = cmds.ikHandle(
        name=node_name(side, "arm", "IK_HANDLE"),
        startJoint=node_name(side, "arm", "IK_JNT"),
        endEffector=node_name(side, "wrist", "IK_JNT"),
        solver="ikRPsolver"
    )
    effector = cmds.rename(effector, node_name(side, "arm", "IK_EFFECTOR"))

    hand_ctrl, hand_zero = make_zeroed_control(
        side,
        "wrist",
        "IK",
        source_joint(side, "wrist"),
        radius=ik_radius,
        normal=(1, 0, 0)
    )
    cmds.parentConstraint(
        hand_ctrl,
        handle,
        maintainOffset=True,
        name=node_name(side, "arm", "IK_HANDLE_PARENT_CNS")
    )
    if stretchy:
        build_stretchy_arm(side, hand_ctrl, rest_length, use_switch)

    pv_name = node_name(side, "arm", "PV_CTRL")
    pv_zero_name = node_name(side, "arm", "PV_ZERO")
    pv_ctrl = cmds.curve(
        name=pv_name,
        degree=1,
        point=[(-1, 0, -1), (0, 0, 1), (1, 0, -1), (-1, 0, -1)]
    )
    cmds.scale(2.5, 2.5, 2.5, pv_ctrl + ".cv[*]", relative=True, objectSpace=True)
    cmds.xform(pv_ctrl, centerPivots=True)
    pv_zero = cmds.group(empty=True, name=pv_zero_name)
    cmds.xform(pv_zero, worldSpace=True, translation=pole_position)
    # Keep the curve's local zero transform so its shape follows the elbow-side
    # zero group instead of remaining at world origin.
    cmds.parent(pv_ctrl, pv_zero, relative=True)
    cmds.poleVectorConstraint(
        pv_ctrl,
        handle,
        name=node_name(side, "arm", "PV_CNS")
    )

    cmds.parent(hand_zero, control_group, absolute=True)
    cmds.parent(pv_zero, control_group, absolute=True)

    lock_hide_channels(hand_ctrl, ("sx", "sy", "sz"))
    lock_hide_channels(pv_ctrl, ("rx", "ry", "rz", "sx", "sy", "sz"))

    print("{}: IK handle, wrist control and Pole Vector control created".format(side))
    return {
        "handle": handle,
        "effector": effector,
        "hand_ctrl": hand_ctrl,
        "hand_zero": hand_zero,
        "pv_ctrl": pv_ctrl,
        "pv_zero": pv_zero,
    }


def detect_length_axis(parent_joint, child_joint):
    """Return the joint-local axis most aligned with the child-joint direction."""
    child_world = world_position(child_joint)
    parent_world_matrix = om.MMatrix(
        cmds.xform(parent_joint, query=True, worldSpace=True, matrix=True)
    )
    child_local = om.MPoint(child_world[0], child_world[1], child_world[2], 1.0) * parent_world_matrix.inverse()
    components = (child_local.x, child_local.y, child_local.z)
    axis_index = max(range(3), key=lambda index: abs(components[index]))
    if abs(components[axis_index]) < 1e-8:
        raise RuntimeError("Could not detect a length axis for {}".format(parent_joint))
    return ("X", "Y", "Z")[axis_index]


def connect_stretch_scales(joint, child_joint, length_plug, inverse_plug):
    """Connect stretch along the detected local axis and compensate the other axes."""
    length_axis = detect_length_axis(joint, child_joint)
    other_axes = [axis for axis in "XYZ" if axis != length_axis]
    cmds.connectAttr(length_plug, joint + ".scale" + length_axis, force=True)
    for axis, source_plug in zip(other_axes, inverse_plug):
        cmds.connectAttr(source_plug, joint + ".scale" + axis, force=True)
    print("{}: detected {} as length axis".format(joint, length_axis))
    return length_axis


def build_stretchy_arm(side, hand_ctrl, rest_length, use_switch=False):
    """Create stretchy IK nodes; blend bind-joint scale with the shared FK/IK switch."""
    arm_ik = node_name(side, "arm", "IK_JNT")
    elbow_ik = node_name(side, "elbow", "IK_JNT")
    arm_bind = source_joint(side, "arm")
    elbow_bind = source_joint(side, "elbow")
    start_loc = cmds.spaceLocator(name=node_name(side, "arm", "STRETCH_START_LOC"))[0]
    end_loc = cmds.spaceLocator(name=node_name(side, "arm", "STRETCH_END_LOC"))[0]
    cmds.xform(start_loc, worldSpace=True, translation=world_position(arm_ik))
    cmds.xform(end_loc, worldSpace=True, translation=world_position(hand_ctrl))
    cmds.pointConstraint(arm_ik, start_loc, maintainOffset=False)
    cmds.pointConstraint(hand_ctrl, end_loc, maintainOffset=False)
    cmds.setAttr(start_loc + ".visibility", 0)
    cmds.setAttr(end_loc + ".visibility", 0)

    distance = cmds.createNode("distanceBetween", name=node_name(side, "arm", "STRETCH_DB"))
    cmds.connectAttr(start_loc + ".worldPosition[0]", distance + ".point1", force=True)
    cmds.connectAttr(end_loc + ".worldPosition[0]", distance + ".point2", force=True)

    condition = cmds.createNode("condition", name=node_name(side, "arm", "STRETCH_CONDITION"))
    cmds.setAttr(condition + ".operation", 2)
    cmds.connectAttr(distance + ".distance", condition + ".firstTerm", force=True)
    cmds.setAttr(condition + ".secondTerm", rest_length)
    cmds.connectAttr(distance + ".distance", condition + ".colorIfTrueR", force=True)
    cmds.setAttr(condition + ".colorIfFalseR", rest_length)

    stretch = cmds.createNode("multiplyDivide", name=node_name(side, "arm", "STRETCH_MD"))
    cmds.setAttr(stretch + ".operation", 2)
    cmds.connectAttr(condition + ".outColorR", stretch + ".input1X", force=True)
    cmds.setAttr(stretch + ".input2X", rest_length)

    volume = cmds.createNode("multiplyDivide", name=node_name(side, "arm", "VOLUME_MD"))
    cmds.setAttr(volume + ".operation", 2)
    cmds.setAttr(volume + ".input1X", 1)
    cmds.connectAttr(stretch + ".outputX", volume + ".input2X", force=True)

    connect_stretch_scales(
        arm_ik, elbow_ik, stretch + ".outputX",
        (volume + ".outputX", volume + ".outputX")
    )
    connect_stretch_scales(
        elbow_ik, node_name(side, "wrist", "IK_JNT"), stretch + ".outputX",
        (volume + ".outputX", volume + ".outputX")
    )

    blend = cmds.createNode("blendColors", name=node_name(side, "arm", "BIND_STRETCH_BLEND"))
    # blendColors computes color1 * blender + color2 * (1 - blender).
    # fk2ik is 0 in FK (no bind stretch) and 1 in IK (apply stretch),
    # so keep unit scale in color2 and feed stretch into color1.
    cmds.setAttr(blend + ".color2R", 1)
    cmds.setAttr(blend + ".color2G", 1)
    cmds.setAttr(blend + ".color2B", 1)
    cmds.connectAttr(stretch + ".outputX", blend + ".color1R", force=True)
    cmds.connectAttr(volume + ".outputX", blend + ".color1G", force=True)
    cmds.connectAttr(volume + ".outputX", blend + ".color1B", force=True)
    if use_switch:
        shoulder = find_shoulder_control(side)
        if not shoulder:
            raise RuntimeError("Stretch with FK/IK blending requires a shoulder control")
        driver = get_or_add_switch_attribute(shoulder)
        cmds.connectAttr(driver, blend + ".blender", force=True)
    else:
        cmds.setAttr(blend + ".blender", 1)
    connect_stretch_scales(
        arm_bind, elbow_bind, blend + ".outputR",
        (blend + ".outputG", blend + ".outputB")
    )
    connect_stretch_scales(
        elbow_bind, source_joint(side, "wrist"), blend + ".outputR",
        (blend + ".outputG", blend + ".outputB")
    )


def lock_hide_channels(node, channels):
    for channel in channels:
        plug = node + "." + channel
        if cmds.objExists(plug):
            cmds.setAttr(plug, lock=True, keyable=False, channelBox=False)


def add_driven_key(driver, driven, driver_value, value):
    cmds.setDrivenKeyframe(
        driven,
        currentDriver=driver,
        driverValue=driver_value,
        value=value
    )


def get_or_add_switch_attribute(control):
    if not cmds.attributeQuery(FK_IK_ATTRIBUTE, node=control, exists=True):
        cmds.addAttr(
            control,
            longName=FK_IK_ATTRIBUTE,
            niceName="FK to IK",
            attributeType="double",
            minValue=0,
            maxValue=1,
            defaultValue=0,
            keyable=True
        )
    else:
        cmds.addAttr(control + "." + FK_IK_ATTRIBUTE, edit=True, minValue=0, maxValue=1)
        cmds.setAttr(control + "." + FK_IK_ATTRIBUTE, keyable=True)
    return control + "." + FK_IK_ATTRIBUTE


def set_switch_keys(driver, constraint, ik_alias, fk_alias):
    # 0 = FK, 1 = IK
    add_driven_key(driver, constraint + "." + fk_alias, 0, 1)
    add_driven_key(driver, constraint + "." + ik_alias, 0, 0)
    add_driven_key(driver, constraint + "." + fk_alias, 1, 0)
    add_driven_key(driver, constraint + "." + ik_alias, 1, 1)


def build_ik_fk_switch(side, add_wrist_orientation=False):
    """Step 4: add fk2ik, drive bind weights/visibility and lock unused channels."""
    require_source_joints(side)
    require_nodes([node_name(side, part, "IK_JNT") for part in ARM_PARTS])
    require_nodes([node_name(side, part, "FK_JNT") for part in ARM_PARTS])
    require_nodes([node_name(side, part, "FK_CTRL") for part in ARM_PARTS])
    require_nodes([
        generated_name(side, "CONTROLS_GRP"),
        node_name(side, "wrist", "IK_CTRL"),
        node_name(side, "arm", "PV_CTRL"),
    ])
    ensure_names_free(output_names_step4(side, add_wrist_orientation))

    shoulder_ctrl = find_shoulder_control(side)
    if not shoulder_ctrl:
        raise RuntimeError("No shoulder controller was found or created in Step 2")
    driver = get_or_add_switch_attribute(shoulder_ctrl)

    bind_constraints = {}
    for part in ARM_PARTS:
        constraint = node_name(side, part, "IKFK_ORIENT_CNS")
        require_nodes([constraint])
        aliases = cmds.orientConstraint(
            constraint,
            query=True,
            weightAliasList=True
        )
        if len(aliases) != 2:
            raise RuntimeError("Expected IK and FK target weights on {}".format(constraint))
        target_list = cmds.orientConstraint(constraint, query=True, targetList=True)
        ik_alias = None
        fk_alias = None
        for alias, target in zip(aliases, target_list):
            short_target = cmds.ls(target, shortNames=True)[0]
            if short_target == node_name(side, part, "IK_JNT"):
                ik_alias = alias
            elif short_target == node_name(side, part, "FK_JNT"):
                fk_alias = alias
        if ik_alias is None or fk_alias is None:
            raise RuntimeError("Could not map IK/FK targets on {}".format(constraint))
        set_switch_keys(driver, constraint, ik_alias, fk_alias)
        bind_constraints[part] = constraint

    if add_wrist_orientation:
        wrist_constraint = cmds.orientConstraint(
            node_name(side, "wrist", "FK_CTRL"),
            node_name(side, "wrist", "IK_JNT"),
            maintainOffset=True,
            name=node_name(side, "wrist", "IK_WRIST_ORIENT_CNS")
        )[0]
        wrist_alias = cmds.orientConstraint(
            wrist_constraint,
            query=True,
            weightAliasList=True
        )[0]
        add_driven_key(driver, wrist_constraint + "." + wrist_alias, 0, 0)
        add_driven_key(driver, wrist_constraint + "." + wrist_alias, 1, 1)

    fk_controls = [node_name(side, part, "FK_CTRL") for part in ARM_PARTS]
    ik_controls = [node_name(side, "wrist", "IK_CTRL"), node_name(side, "arm", "PV_CTRL")]
    for control in fk_controls:
        add_driven_key(driver, control + ".visibility", 0, 1)
        add_driven_key(driver, control + ".visibility", 1, 0)
    for control in ik_controls:
        add_driven_key(driver, control + ".visibility", 0, 0)
        add_driven_key(driver, control + ".visibility", 1, 1)

    cmds.setAttr(driver, 0)
    print("{}: fk2ik switch and visibility keys created".format(side))
    return bind_constraints


def all_output_names(side, add_wrist_orientation, build_mode="Both (IK/FK)", stretchy=False):
    modes = ("IK", "FK") if build_mode == "Both (IK/FK)" else (build_mode.split()[0],)
    names = output_names_step1(side, modes)
    if "FK" in modes:
        names += output_names_step2(side)
    if "IK" in modes:
        names += output_names_step3(side, stretchy)
    if len(modes) == 2:
        names += output_names_step4(side, add_wrist_orientation)
    if find_shoulder_control(side):
        names = [name for name in names if name not in (
            node_name(side, "shoulder", "CTRL"),
            node_name(side, "shoulder", "ZERO"),
            node_name(side, "shoulder", "ORIENT_CNS"),
        )]
    return names


def build_all_for_side(side, add_wrist_orientation, fk_radius, ik_radius, shoulder_radius, build_mode="Both (IK/FK)", stretchy=False):
    modes = ("IK", "FK") if build_mode == "Both (IK/FK)" else (build_mode.split()[0],)
    build_joint_chains(side, modes)
    if "FK" in modes:
        build_fk_controls(side, fk_radius, shoulder_radius)
    if "IK" in modes:
        build_ik_controls(side, ik_radius, stretchy, use_switch=(len(modes) == 2))
    if len(modes) == 2:
        build_ik_fk_switch(side, add_wrist_orientation)


def show_rigging_ui():
    window_name = "armIkFkWindow"
    if cmds.window(window_name, exists=True):
        cmds.deleteUI(window_name)

    window = cmds.window(window_name, title="Arm IK FK Control Builder", sizeable=True)

    cmds.columnLayout(adjustableColumn=True, rowSpacing=8, columnAttach=("both", 10))

    cmds.button(
        label="Build All Steps for Selected",
        command=lambda *_: run_action("Build All Steps for Selected", "all"),
        height=32,
        backgroundColor=(0.35, 0.55, 0.35)
    )
    cmds.separator(height=8, style="in")

    sides_ui = cmds.checkBoxGrp(
        numberOfCheckBoxes=3,
        label="Build sides",
        labelArray3=("Both", "Left", "Right"),
        value1=True,
        value2=False,
        value3=False,
        onCommand1=lambda *_: set_side_mode(1),
        onCommand2=lambda *_: set_side_mode(2),
        onCommand3=lambda *_: set_side_mode(3),
        offCommand1=lambda *_: ensure_side_mode_selected(),
        offCommand2=lambda *_: ensure_side_mode_selected(),
        offCommand3=lambda *_: ensure_side_mode_selected()
    )
    build_mode_ui = cmds.checkBoxGrp(
        numberOfCheckBoxes=3,
        label="Build mode",
        labelArray3=("Both IK/FK", "FK only", "IK only"),
        value1=True,
        value2=False,
        value3=False,
        onCommand1=lambda *_: set_build_mode(1),
        onCommand2=lambda *_: set_build_mode(2),
        onCommand3=lambda *_: set_build_mode(3),
        offCommand1=lambda *_: ensure_build_mode_selected(),
        offCommand2=lambda *_: ensure_build_mode_selected(),
        offCommand3=lambda *_: ensure_build_mode_selected()
    )
    
    cmds.text(label="Bind joint names (side prefix is added from Build sides)", align="left")
    shoulder_name_ui = cmds.textFieldGrp(label="shoulder", text=SOURCE_NAMES["shoulder"])
    arm_name_ui = cmds.textFieldGrp(label="Arm", text=SOURCE_NAMES["arm"])
    elbow_name_ui = cmds.textFieldGrp(label="Elbow", text=SOURCE_NAMES["elbow"])
    wrist_name_ui = cmds.textFieldGrp(label="Wrist", text=SOURCE_NAMES["wrist"])
    cmds.separator(height=6, style="in")



    def selected_sides():
        both_on, left_on, right_on = cmds.checkBoxGrp(
            sides_ui, query=True, valueArray3=True
        )
        if both_on or (left_on and right_on):
            return ["L", "R"]
        if left_on:
            return ["L"]
        if right_on:
            return ["R"]
        return ["L", "R"]

    def set_side_mode(mode_index):
        values = (mode_index == 1, mode_index == 2, mode_index == 3)
        cmds.checkBoxGrp(sides_ui, edit=True, valueArray3=values)

    def ensure_side_mode_selected():
        values = cmds.checkBoxGrp(sides_ui, query=True, valueArray3=True)
        if not any(values):
            set_side_mode(1)

    def read_ui_settings():
        SOURCE_NAMES.update({
            "shoulder": cmds.textFieldGrp(shoulder_name_ui, query=True, text=True).strip(),
            "arm": cmds.textFieldGrp(arm_name_ui, query=True, text=True).strip(),
            "elbow": cmds.textFieldGrp(elbow_name_ui, query=True, text=True).strip(),
            "wrist": cmds.textFieldGrp(wrist_name_ui, query=True, text=True).strip(),
        })
        if any(
            not name or name.startswith(("L_", "R_"))
            for name in SOURCE_NAMES.values()
        ):
            raise RuntimeError("Enter each joint name without a side prefix")
        sides = selected_sides()
        selected_mode = next((i + 1 for i, checked in enumerate(
            cmds.checkBoxGrp(build_mode_ui, query=True, valueArray3=True)
        ) if checked), 1)
        return {
            "sides": sides,
            "mode": ("Both (IK/FK)", "FK only", "IK only")[selected_mode - 1],
            "modes": ("IK", "FK") if selected_mode == 1 else (("FK",) if selected_mode == 2 else ("IK",)),
            "wrist_orientation": cmds.checkBox(wrist_orientation_ui, query=True, value=True),
            "stretchy": cmds.checkBox(stretchy_ui, query=True, value=True),
            "fk_radius": cmds.floatFieldGrp(fk_radius_ui, query=True, value1=True),
            "ik_radius": cmds.floatFieldGrp(ik_radius_ui, query=True, value1=True),
            "shoulder_radius": cmds.floatFieldGrp(shoulder_radius_ui, query=True, value1=True),
        }

    def preflight_step(sides, action, settings):
        modes = settings["modes"]
        for side in sides:
            require_source_joints(side)
            if action == 1:
                names = output_names_step1(side, modes)
            elif action == 2:
                require_nodes([node_name(side, part, "FK_JNT") for part in ARM_PARTS])
                names = output_names_step2(side)
            elif action == 3:
                require_nodes([node_name(side, part, "IK_JNT") for part in ARM_PARTS])
                names = output_names_step3(side, settings["stretchy"])
            elif action == 4:
                names = output_names_step4(side, settings["wrist_orientation"])
            else:
                names = all_output_names(side, settings["wrist_orientation"], settings["mode"], settings["stretchy"])
            ensure_names_free(names)

    def run_action(label, action):
        try:
            settings = read_ui_settings()
            sides = settings["sides"]
            modes = settings["modes"]
            add_wrist_orientation = settings["wrist_orientation"]
            stretchy = settings["stretchy"]
            fk_radius = settings["fk_radius"]
            ik_radius = settings["ik_radius"]
            shoulder_radius = settings["shoulder_radius"]
            if min(fk_radius, ik_radius, shoulder_radius) <= 0:
                raise RuntimeError("NURBS circle radii must be greater than zero")
            if action == "all":
                preflight_step(sides, "all", settings)
                for side in sides:
                    build_all_for_side(side, add_wrist_orientation, fk_radius, ik_radius, shoulder_radius, settings["mode"], stretchy)
            elif action == 1:
                preflight_step(sides, 1, settings)
                for side in sides:
                    build_joint_chains(side, modes)
            elif action == 2:
                if "FK" not in modes:
                    raise RuntimeError("FK Controls are not part of the selected build mode")
                preflight_step(sides, 2, settings)
                for side in sides:
                    build_fk_controls(side, fk_radius, shoulder_radius)
            elif action == 3:
                if "IK" not in modes:
                    raise RuntimeError("IK Controls are not part of the selected build mode")
                preflight_step(sides, 3, settings)
                for side in sides:
                    build_ik_controls(side, ik_radius, stretchy, use_switch=(len(modes) == 2))
            elif action == 4:
                if len(modes) != 2:
                    raise RuntimeError("IK/FK Switch requires Both (IK/FK) build mode")
                preflight_step(sides, 4, settings)
                for side in sides:
                    build_ik_fk_switch(side, add_wrist_orientation)

            cmds.inViewMessage(
                statusMessage="{} complete".format(label),
                position="topCenter",
                fade=True
            )
        except Exception as exc:
            cmds.warning("{} failed: {}".format(label, exc))
            cmds.confirmDialog(
                title="Arm IK FK Rig Builder",
                message=str(exc),
                button=["OK"]
            )

    cmds.text(label="Step 1 — Joint Chains", align="left", font="boldLabelFont")
    cmds.text(label="Duplicate the selected IK/FK joint chains and constrain the bind joints.", align="left")
    cmds.button(
        label="Build Joint Chains",
        command=lambda *_: run_action("Step 1", 1)
    )

    cmds.separator(height=6, style="in")
    fk_step_title = cmds.text(label="Step 2 — FK Controls", align="left", font="boldLabelFont")
    fk_step_description = cmds.text(label="Create aligned FK controls, zero groups and the FK hierarchy.", align="left")
    fk_radius_ui = cmds.floatFieldGrp(
        numberOfFields=1,
        label="FK circle radius",
        value1=8.0,
        precision=2
    )
    shoulder_radius_ui = cmds.floatFieldGrp(
        numberOfFields=1,
        label="shoulder circle radius",
        value1=12.0,
        precision=2
    )
    fk_step_button = cmds.button(
        label="Build FK Controls",
        command=lambda *_: run_action("Step 2", 2)
    )

    cmds.separator(height=6, style="in")
    ik_step_title = cmds.text(label="Step 3 — IK Controls", align="left", font="boldLabelFont")
    ik_step_description = cmds.text(label="Create IK handle, wrist control and Pole Vector control.", align="left")
    ik_radius_ui = cmds.floatFieldGrp(
        numberOfFields=1,
        label="IK wrist circle radius",
        value1=12.0,
        precision=2
    )
    stretchy_ui = cmds.checkBox(
        label="Enable stretchy IK (auto-detect joint length axes)",
        value=False
    )
    ik_step_button = cmds.button(
        label="Build IK Controls",
        command=lambda *_: run_action("Step 3", 3)
    )

    cmds.separator(height=6, style="in")
    switch_step_title = cmds.text(label="Step 4 — IK/FK Switch", align="left", font="boldLabelFont")
    switch_step_description = cmds.text(label="Available only in Both (IK/FK) mode; connect fk2ik to bind weights and control visibility.", align="left")
    wrist_orientation_ui = cmds.checkBox(
        label="Drive IK wrist orientation from the FK wrist control",
        value=True
    )
    switch_step_button = cmds.button(
        label="Build IK/FK Switch",
        command=lambda *_: run_action("Step 4", 4)
    )

    def current_build_mode_index():
        values = cmds.checkBoxGrp(build_mode_ui, query=True, valueArray3=True)
        return next((i + 1 for i, checked in enumerate(values) if checked), 1)

    def update_build_mode_ui(*_):
        mode_index = current_build_mode_index()
        fk_enabled = mode_index != 3
        ik_enabled = mode_index != 2
        switch_enabled = mode_index == 1
        for control in (
            fk_step_title, fk_step_description, fk_radius_ui,
            shoulder_radius_ui, fk_step_button
        ):
            cmds.control(control, edit=True, enable=fk_enabled)
        for control in (
            ik_step_title, ik_step_description, ik_radius_ui, stretchy_ui, ik_step_button
        ):
            cmds.control(control, edit=True, enable=ik_enabled)
        for control in (
            switch_step_title, switch_step_description,
            wrist_orientation_ui, switch_step_button
        ):
            cmds.control(control, edit=True, enable=switch_enabled)

    def set_build_mode(mode_index):
        values = (mode_index == 1, mode_index == 2, mode_index == 3)
        cmds.checkBoxGrp(build_mode_ui, edit=True, valueArray3=values)
        update_build_mode_ui()

    def ensure_build_mode_selected():
        values = cmds.checkBoxGrp(build_mode_ui, query=True, valueArray3=True)
        if not any(values):
            set_build_mode(1)

    update_build_mode_ui()
    cmds.showWindow(window)
    return window

show_rigging_ui()
