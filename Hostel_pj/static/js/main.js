/**
 * main.js
 * Main JavaScript file for the Real Estate Platform.
 * Handles: favorite toggling, favorite comparison, and interactive features.
 */

document.addEventListener('DOMContentLoaded', function() {

    /**
     * FAVORITE TOGGLE (AJAX)
     * When the user clicks a favorite button, sends an AJAX request
     * to toggle the favorite status without reloading the page.
     */
    document.querySelectorAll('.favorite-btn').forEach(function(btn) {
        btn.addEventListener('click', function(e) {
            e.preventDefault();
            var propertyId = this.getAttribute('data-property-id');
            var button = this;

            // Get CSRF token from cookies (Django requires it for POST)
            function getCookie(name) {
                var cookieValue = null;
                if (document.cookie && document.cookie !== '') {
                    var cookies = document.cookie.split(';');
                    for (var i = 0; i < cookies.length; i++) {
                        var cookie = cookies[i].trim();
                        if (cookie.substring(0, name.length + 1) === (name + '=')) {
                            cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                            break;
                        }
                    }
                }
                return cookieValue;
            }

            // Send the favorite toggle request
            fetch('/property/' + propertyId + '/favorite/', {
                method: 'POST',
                headers: {
                    'X-CSRFToken': getCookie('csrftoken'),
                    'X-Requested-With': 'XMLHttpRequest',
                },
            })
            .then(function(response) { return response.json(); })
            .then(function(data) {
                // Update the heart icon based on favorite status
                var icon = button.querySelector('i');
                if (data.is_favorited) {
                    icon.classList.add('fill');
                    button.classList.remove('btn-outline-danger');
                    button.classList.add('btn-danger');
                } else {
                    icon.classList.remove('fill');
                    button.classList.remove('btn-danger');
                    button.classList.add('btn-outline-danger');
                }
            })
            .catch(function(error) {
                console.error('Error toggling favorite:', error);
            });
        });
    });

    /**
     * AUTO-DISMISS ALERTS
     * Automatically hide Django message alerts after 5 seconds.
     */
    setTimeout(function() {
        document.querySelectorAll('.alert-dismissible').forEach(function(alert) {
            var bsAlert = bootstrap.Alert.getOrCreateInstance(alert);
            bsAlert.close();
        });
    }, 5000);

});
