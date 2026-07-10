/**
 * ApexBill - Core JavaScript Logic
 */

// Toggle Dark and Light themes and persist state
function toggleColorTheme() {
    const htmlEl = document.documentElement;
    const metaScheme = document.querySelector('meta[name="color-scheme"]');
    
    // Check current theme state
    const currentTheme = htmlEl.getAttribute('data-bs-theme') || 'light';
    const nextTheme = currentTheme === 'dark' ? 'light' : 'dark';
    
    // Apply changes
    htmlEl.setAttribute('data-bs-theme', nextTheme);
    if (metaScheme) {
        metaScheme.content = nextTheme;
    }
    
    // Save to storage
    localStorage.setItem("color-scheme", nextTheme);
}

// React to system OS preference adjustments at runtime
window.matchMedia("(prefers-color-scheme: dark)").addEventListener("change", (e) => {
    // Only apply if user hasn't explicitly set a preference override in localStorage
    if (!localStorage.getItem("color-scheme")) {
        const newSystemTheme = e.matches ? "dark" : "light";
        document.documentElement.setAttribute('data-bs-theme', newSystemTheme);
        const metaScheme = document.querySelector('meta[name="color-scheme"]');
        if (metaScheme) {
            metaScheme.content = newSystemTheme;
        }
    }
});

// Setup global form input validations
document.addEventListener("DOMContentLoaded", () => {
    // Form fields validation helper
    const forms = document.querySelectorAll(".needs-validation");
    Array.from(forms).forEach((form) => {
        form.addEventListener("submit", (event) => {
            if (!form.checkValidity()) {
                event.preventDefault();
                event.stopPropagation();
            }
            form.classList.add("was-validated");
        }, false);
    });

    // Automatically remove bootstrap alert alerts after 5 seconds
    const alerts = document.querySelectorAll(".alert-dismissible");
    alerts.forEach((alert) => {
        setTimeout(() => {
            const bsAlert = bootstrap.Alert.getOrCreateInstance(alert);
            if (bsAlert) {
                bsAlert.close();
            }
        }, 5000);
    });
});
