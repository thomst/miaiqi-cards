(function() {
    "use strict";

    document.addEventListener('DOMContentLoaded', function() {
        document.querySelectorAll('section.welcome-section .menu-toggle').forEach(function(button) {
            const section = button.closest('section.welcome-section');
            const menu = section.querySelector(':scope > ul.menu');

            function setMenuOpen(open) {
                section.classList.toggle('menu-open', open);
                button.setAttribute('aria-expanded', String(open));
                button.setAttribute('aria-label', open ? 'Menü schließen' : 'Menü öffnen');
            }

            button.addEventListener('click', function(event) {
                // The button sits inside the title link; prevent it from navigating to the section.
                event.preventDefault();
                setMenuOpen(button.getAttribute('aria-expanded') !== 'true');
            });

            menu.addEventListener('click', function(event) {
                if (event.target.closest('a')) setMenuOpen(false);
            });

            document.addEventListener('keydown', function(event) {
                if (event.key === 'Escape' && button.getAttribute('aria-expanded') === 'true') {
                    setMenuOpen(false);
                    button.focus();
                }
            });
        });
    });
})();
