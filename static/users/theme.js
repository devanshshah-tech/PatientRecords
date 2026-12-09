(() => {
    const key = 'patientrecords.theme';
    const system = window.matchMedia('(prefers-color-scheme: dark)');
    const root = document.documentElement;
    const normalize = value => value === 'light' || value === 'dark' ? value : 'system';
    let preference = 'system';
    try {
        preference = normalize(window.localStorage.getItem(key));
    } catch {
        // Some browsers block storage. The system theme still works.
    }

    function applyTheme() {
        root.dataset.theme = preference === 'system' ? (system.matches ? 'dark' : 'light') : preference;
    }

    applyTheme();
    if (system.addEventListener) system.addEventListener('change', applyTheme);
    else system.addListener(applyTheme);

    document.addEventListener('DOMContentLoaded', () => {
        const picker = document.getElementById('theme-preference');
        if (!picker) return;
        picker.value = preference;
        picker.closest('[data-theme-control]').hidden = false;
        picker.addEventListener('change', () => {
            preference = normalize(picker.value);
            applyTheme();
            try {
                window.localStorage.setItem(key, preference);
            } catch {
                // The change still applies to the current page.
            }
        });
        window.addEventListener('storage', event => {
            if (event.key !== key && event.key !== null) return;
            preference = normalize(event.newValue);
            picker.value = preference;
            applyTheme();
        });
    });
})();
