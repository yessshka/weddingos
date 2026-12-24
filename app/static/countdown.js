(() => {
    const countdown = document.getElementById('wedding-countdown');
    if (!countdown) return;

    const date = countdown.dataset.weddingDate;
    const target = new Date(`${date}T00:00:00`).getTime();

    const daysEl = document.getElementById('countdown-days');
    const hoursEl = document.getElementById('countdown-hours');
    const minutesEl = document.getElementById('countdown-minutes');
    const secondsEl = document.getElementById('countdown-seconds');

    const update = () => {
        const remaining = target - Date.now();

        if (remaining <= 0) {
            countdown.innerHTML = '<h2 class="h4 mb-0">Сегодня наш день! ♥</h2>';
            return;
        }

        const days = Math.floor(remaining / 86400000);
        const hours = Math.floor((remaining % 86400000) / 3600000);
        const minutes = Math.floor((remaining % 3600000) / 60000);
        const seconds = Math.floor((remaining % 60000) / 1000);

        daysEl.textContent = days;
        hoursEl.textContent = String(hours).padStart(2, '0');
        minutesEl.textContent = String(minutes).padStart(2, '0');
        secondsEl.textContent = String(seconds).padStart(2, '0');
    };

    update();
    setInterval(update, 1000);
})();
