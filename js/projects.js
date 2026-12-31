// Shared project renderer: index.html shows featured only, projects.html shows all.
// Data lives in projects.json; homepage entries have "featured": true.
function renderProjects(options) {
  const featuredOnly = !!(options && options.featuredOnly);
  const onlyCategory = options && options.category;
  fetch("projects.json")
    .then((res) => res.json())
    .then((data) => {
      const btnContainer = document.getElementById("section-buttons");
      const container = document.getElementById("projects-container");
      btnContainer.innerHTML = "";
      container.innerHTML = "";
      // "Art & Tech" merges Tech Art (first) + Interactive Sketches.
      const merged = {};
      for (const key in data) {
        if (key === "Tech Art" || key === "Interactive Sketches") {
          merged["Art & Tech"] = (merged["Art & Tech"] || []).concat(data[key]);
        } else {
          merged[key] = data[key];
        }
      }
      // Ensure Tech Art projects come before sketches regardless of JSON order.
      if (data["Tech Art"] && data["Interactive Sketches"]) {
        merged["Art & Tech"] = data["Tech Art"].concat(data["Interactive Sketches"]);
      }
      const order = ["Digital Games", "Art & Tech", "Physical Games", "3D Animations"];
      const categories = Object.keys(merged).sort((a, b) => {
        const ia = order.indexOf(a), ib = order.indexOf(b);
        return (ia === -1 ? order.length : ia) - (ib === -1 ? order.length : ib);
      });
      for (const category of categories) {
        if (onlyCategory && category !== onlyCategory) continue;
        const projects = merged[category].filter((p) => !p.hidden && (!featuredOnly || p.featured));
        if (!projects.length) continue;
        const btn = document.createElement("a");
        btn.className = "category_btn";
        btn.href = "#" + category.replace(/[^a-zA-Z0-9]/g, "");
        const btnTitle = document.createElement("h3");
        btnTitle.className = "p2 block-display";
        btnTitle.textContent = category;
        btn.appendChild(btnTitle);
        btnContainer.appendChild(btn);
        const section = document.createElement("section");
        section.id = category.replace(/[^a-zA-Z0-9]/g, "");
        const h2 = document.createElement("h2");
        h2.textContent = category;
        section.appendChild(h2);
        projects.forEach((p) => {
          const a = document.createElement("a");
          a.href = p.link || "#";
          const itemDiv = document.createElement("div");
          itemDiv.className = "link-outline proj-content";
          const coverImg = document.createElement("img");
          coverImg.className = "image";
          coverImg.src = p.cover || "";
          coverImg.alt = p.title || "";
          let hoverNode = null;
          if (p.hover && p.hoverType === "video") {
            hoverNode = document.createElement("div");
            hoverNode.className = "image-secondary";
            const video = document.createElement("video");
            video.autoplay = video.loop = video.muted = video.playsInline = true;
            video.style.cssText = "width:100%;height:100%;object-fit:cover";
            const source = document.createElement("source");
            source.src = window.pickVideoSrc ? window.pickVideoSrc(p.hover) : p.hover;
            video.appendChild(source);
            hoverNode.appendChild(video);
          } else if (p.hover) {
            hoverNode = document.createElement("img");
            hoverNode.className = "image-secondary";
            hoverNode.src = p.hover;
            hoverNode.alt = (p.title || "") + " hover";
            hoverNode.style.cssText = "width:100%;max-height:500px;object-fit:cover";
          }
          if (p.pixel) {
            coverImg.classList.add("pixel");
            if (hoverNode) hoverNode.classList.add("pixel");
          }
          const textDiv = document.createElement("div");
          textDiv.className = "proj-text";
          const titleH3 = document.createElement("h3");
          titleH3.textContent = p.title || "";
          textDiv.append(titleH3, document.createElement("br"), document.createElement("br"));
          const metaP = document.createElement("p");
          metaP.innerHTML = `${p.date || ""}<br>${p.tools || ""}<br>${p.role || ""}`;
          textDiv.appendChild(metaP);
          if (p.description) {
            const descP = document.createElement("p");
            descP.className = "proj-description";
            descP.textContent = p.description;
            textDiv.appendChild(descP);
          }
          const mediaContainer = document.createElement("div");
          mediaContainer.appendChild(coverImg);
          if (hoverNode) mediaContainer.appendChild(hoverNode);
          itemDiv.append(mediaContainer, textDiv);
          a.appendChild(itemDiv);
          section.appendChild(a);
        });
        if (category === "Art & Tech" && options && options.notesLink) {
          const notesLink = document.createElement("p");
          notesLink.className = "link-underline";
          notesLink.innerHTML = '<a href="/notes/">Learning Notes →</a> — rigging, Maya Python, shader & VFX notes';
          section.appendChild(notesLink);
        }
        container.appendChild(section);
      }
    })
    .catch((err) => console.error("Project load failed:", err));
}
