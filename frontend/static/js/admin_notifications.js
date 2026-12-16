(function () {
    var bell = document.querySelector('[data-notification-endpoint]');
    var list = document.querySelector('[data-notification-list]');
    if (!bell || !list) return;

    var badge = bell.querySelector('.alee-notification-count');
    var allLink = list.querySelector('.alee-notification-view-all');

    function renderNotifications(data) {
        badge.textContent = data.unread_count;
        badge.hidden = data.unread_count === 0;
        bell.setAttribute('aria-label', data.unread_count
            ? 'Notifications, ' + data.unread_count + ' unread'
            : 'Notifications');

        list.querySelectorAll('.alee-notification-item, .alee-notification-empty').forEach(function (item) {
            item.remove();
        });

        if (!data.notifications.length) {
            var empty = document.createElement('p');
            empty.className = 'alee-notification-empty';
            empty.textContent = 'No inquiries yet.';
            list.insertBefore(empty, allLink);
            return;
        }

        data.notifications.forEach(function (notification) {
            var link = document.createElement('a');
            link.className = 'alee-notification-item' + (notification.unread ? ' is-unread' : '');
            link.href = notification.url;

            var name = document.createElement('span');
            name.textContent = notification.name + ' sent an inquiry';
            var time = document.createElement('time');
            time.textContent = notification.created_at;
            link.appendChild(name);
            link.appendChild(time);
            list.insertBefore(link, allLink);
        });
    }

    function refreshNotifications() {
        fetch(bell.dataset.notificationEndpoint, {
            credentials: 'same-origin',
            headers: { Accept: 'application/json' },
            cache: 'no-store',
        })
            .then(function (response) {
                if (!response.ok) throw new Error('Could not refresh notifications.');
                return response.json();
            })
            .then(renderNotifications)
            .catch(function (error) {
                console.error('Notification refresh failed:', error);
            });
    }

    window.setInterval(refreshNotifications, 30000);
})();
