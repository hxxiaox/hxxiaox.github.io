// Videos are stored as both .webm (VP9, smaller) and .mp4 (H.264, universal).
// References point to .mp4; swap to .webm when the browser can play VP9.
// If the .webm file does not exist, fall back to the .mp4 on error.
(function () {
  var probe = document.createElement('video');
  var canWebm = !!probe.canPlayType && probe.canPlayType('video/webm; codecs="vp9"') !== '';
  window.pickVideoSrc = function (src) {
    if (!src) return src;
    return src.replace(/\.(mp4|mov|webm)(\?.*)?$/i, canWebm ? '.webm$2' : '.mp4$2');
  };
  document.addEventListener('error', function (e) {
    var el = e.target;
    if (!el || (el.tagName !== 'VIDEO' && el.tagName !== 'SOURCE')) return;
    var src = el.getAttribute('src') || '';
    if (/\.webm(\?.*)?$/i.test(src)) {
      el.setAttribute('src', src.replace(/\.webm(\?.*)?$/i, '.mp4$1'));
      var video = el.tagName === 'VIDEO' ? el : el.closest('video');
      if (video) video.load();
    }
  }, true);
  document.addEventListener('DOMContentLoaded', function () {
    document.querySelectorAll('video[src], video source[src]').forEach(function (el) {
      var next = window.pickVideoSrc(el.getAttribute('src'));
      if (next !== el.getAttribute('src')) {
        el.setAttribute('src', next);
        var video = el.tagName === 'VIDEO' ? el : el.closest('video');
        if (video) video.load();
      }
    });
  });
})();
