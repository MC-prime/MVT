/**
 * main.js — Client-side interactions for the Real Estate platform.
 * Handles: AJAX favorite toggle, auto-dismiss alerts.
 */

document.addEventListener('DOMContentLoaded', function () {

    /* ============================================================
       FAVORITE TOGGLE (AJAX)
       Sends POST without page reload; toggles heart icon.
       ============================================================ */
    document.querySelectorAll('.favorite-btn').forEach(function (btn) {
        btn.addEventListener('click', function (e) {
            e.preventDefault();
            var id = this.dataset.propertyId;
            var el = this;
            function getCookie(n) {
                var v = null;
                document.cookie.split(';').forEach(function (c) {
                    c = c.trim();
                    if (c.substring(0, n.length + 1) === n + '=') v = decodeURIComponent(c.substring(n.length + 1));
                });
                return v;
            }
            fetch('/property/' + id + '/favorite/', {
                method: 'POST',
                headers: { 'X-CSRFToken': getCookie('csrftoken'), 'X-Requested-With': 'XMLHttpRequest' },
            })
            .then(function (r) { return r.json(); })
            .then(function (d) {
                var icon = el.querySelector('i');
                if (d.is_favorited) {
                    icon.classList.add('fill');
                    el.classList.replace('btn-outline-danger', 'btn-danger');
                } else {
                    icon.classList.remove('fill');
                    el.classList.replace('btn-danger', 'btn-outline-danger');
                }
            });
        });
    });

    /* ============================================================
       AUTO-DISMISS ALERTS
       Fade out Django message banners after 5 seconds.
       ============================================================ */
    setTimeout(function () {
        document.querySelectorAll('.alert-dismissible').forEach(function (a) {
            bootstrap.Alert.getOrCreateInstance(a).close();
        });
    }, 5000);
});
