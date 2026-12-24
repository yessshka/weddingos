(() => {
    'use strict';

    const cta = document.querySelector('[data-invite-polish-cta]');
    if (!cta) return;

    const hero = document.querySelector('.invite-hero');
    const rsvp = document.querySelector('#rsvp');
    if (!hero || !rsvp) return;

    let scheduled = false;

    const update = () => {
        scheduled = false;
        if (window.innerWidth > 680) {
            cta.classList.remove('is-visible');
            return;
        }

        const viewportHeight = window.innerHeight;
        const heroRect = hero.getBoundingClientRect();
        const rsvpRect = rsvp.getBoundingClientRect();
        const heroPassed = heroRect.bottom < viewportHeight * 0.45;
        const beforeRsvp = rsvpRect.top > viewportHeight * 0.3;

        cta.classList.toggle('is-visible', heroPassed && beforeRsvp);
    };

    const requestUpdate = () => {
        if (scheduled) return;
        scheduled = true;
        window.requestAnimationFrame(update);
    };

    window.addEventListener('scroll', requestUpdate, { passive: true });
    window.addEventListener('resize', requestUpdate, { passive: true });
    window.addEventListener('orientationchange', requestUpdate, { passive: true });
    update();
})();
