(() => {
    'use strict';

    const pad = (value) => String(value).padStart(2, '0');

    const plural = (value, forms) => {
        const mod10 = value % 10;
        const mod100 = value % 100;
        if (mod10 === 1 && mod100 !== 11) return forms[0];
        if (mod10 >= 2 && mod10 <= 4 && (mod100 < 12 || mod100 > 14)) return forms[1];
        return forms[2];
    };

    const countdown = document.querySelector('[data-invite-countdown]');

    if (countdown) {
        const rawDate = countdown.dataset.weddingDate || '';
        const target = new Date(`${rawDate}T00:00:00`).getTime();
        const fields = {
            days: {
                node: countdown.querySelector('[data-countdown-days]'),
                label: countdown.querySelector('[data-countdown-label="days"]'),
                forms: ['день', 'дня', 'дней'],
                pad: false,
            },
            hours: {
                node: countdown.querySelector('[data-countdown-hours]'),
                label: countdown.querySelector('[data-countdown-label="hours"]'),
                forms: ['час', 'часа', 'часов'],
                pad: true,
            },
            minutes: {
                node: countdown.querySelector('[data-countdown-minutes]'),
                label: countdown.querySelector('[data-countdown-label="minutes"]'),
                forms: ['минута', 'минуты', 'минут'],
                pad: true,
            },
            seconds: {
                node: countdown.querySelector('[data-countdown-seconds]'),
                label: countdown.querySelector('[data-countdown-label="seconds"]'),
                forms: ['секунда', 'секунды', 'секунд'],
                pad: true,
            },
        };
        const heading = countdown.closest('.countdown__content')?.querySelector('.invite-section__title');

        const renderCountdown = () => {
            if (!Number.isFinite(target)) return;

            const remaining = Math.max(0, target - Date.now());
            const values = {
                days: Math.floor(remaining / 86400000),
                hours: Math.floor((remaining % 86400000) / 3600000),
                minutes: Math.floor((remaining % 3600000) / 60000),
                seconds: Math.floor((remaining % 60000) / 1000),
            };

            Object.entries(fields).forEach(([name, field]) => {
                const value = values[name];
                if (field.node) {
                    field.node.textContent = field.pad ? pad(value) : String(value);
                }
                if (field.label) {
                    field.label.textContent = plural(value, field.forms);
                }
            });

            if (remaining === 0 && heading) {
                heading.textContent = 'Сегодня наш день!';
            }
        };

        renderCountdown();
        window.setInterval(renderCountdown, 1000);
    }

    const revealItems = Array.from(document.querySelectorAll('[data-reveal]'));
    const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

    if (revealItems.length && !reduceMotion && 'IntersectionObserver' in window) {
        const observer = new IntersectionObserver((entries) => {
            entries.forEach((entry) => {
                if (!entry.isIntersecting) return;
                entry.target.classList.add('is-visible');
                observer.unobserve(entry.target);
            });
        }, {
            threshold: 0.12,
            rootMargin: '0px 0px -6% 0px',
        });

        revealItems.forEach((item) => {
            item.classList.add('will-reveal');
            observer.observe(item);
        });
    }
})();
