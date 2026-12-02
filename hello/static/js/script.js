
// ================= DASHBOARD =================

const sidebar = document.getElementById("sidebar");

    // SIDEBAR TOGGLE

    const toggle = document.getElementById("toggle");

    if (toggle) {
        toggle.addEventListener("click", function() {
            sidebar.classList.toggle("open");
        });
    }


    // SIDEBAR NAVIGATION

    const menuItems = document.querySelectorAll(
        ".sidebar-menu .menu-item"
    );

    const contentPanels = document.querySelectorAll(
        ".content-panel"
    );

    menuItems.forEach(function(item) {

        item.addEventListener("click", function(event) {

            event.preventDefault();

            const targetId = item.getAttribute("data-target");

            const targetPanel = document.getElementById(targetId);

            if (!targetPanel) {
                console.log("Panel not found:", targetId);
                return;
            }

            contentPanels.forEach(function(panel) {
                panel.classList.remove("active");
            });

            menuItems.forEach(function(menu) {
                menu.classList.remove("active");
            });

            targetPanel.classList.add("active");

            item.classList.add("active");

        });

    });

// ================= THEME TOGGLE (FIXED) =================
const themeToggle = document.getElementById('themeToggle');
const modeLabel = document.getElementById('modeLabel');

if (themeToggle && modeLabel) {
    function setTheme(theme) {
        if (theme === 'dark') {
            document.body.classList.add('dark-mode');
        } else {
            document.body.classList.remove('dark-mode');
        }
        localStorage.setItem('theme', theme);
        themeToggle.checked = (theme === 'dark');
        modeLabel.textContent = theme === 'dark' ? 'Dark' : 'Light';
    }

    const savedTheme = localStorage.getItem('theme');
    const prefersDark = window.matchMedia('(prefers-color-scheme: dark)').matches;

    if (savedTheme) {
        setTheme(savedTheme);
    } else if (prefersDark) {
        setTheme('dark');
    }

    themeToggle.addEventListener('change', function() {
        setTheme(this.checked ? 'dark' : 'light');
    });
}
function attachLoadingState(formId, buttonId, loadingText) {
    const form = document.getElementById(formId);
    const btn = document.getElementById(buttonId);

    if (form && btn) {
        form.addEventListener('submit', function () {
            btn.disabled = true;
            btn.classList.add('btn-loading');
            btn.innerHTML = `<span class="spinner"></span> ${loadingText}`;
        });
    }
}

// Automatically attach to whichever forms exist on the current page
document.addEventListener('DOMContentLoaded', function () {
    attachLoadingState('loginForm', 'loginBtn', 'Logging in...');
    attachLoadingState('signupForm', 'signupBtn', 'Creating account...');
    attachLoadingState('changePasswordForm', 'changePasswordBtn', 'Updating password...');
});

