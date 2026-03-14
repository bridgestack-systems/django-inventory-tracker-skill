// Auto-dismiss alerts after 5 seconds
document.addEventListener('DOMContentLoaded', function() {
    const alerts = document.querySelectorAll('.alert.alert-success');
    alerts.forEach(function(alert) {
        setTimeout(function() {
            const bsAlert = bootstrap.Alert.getOrCreateInstance(alert);
            if (bsAlert) bsAlert.close();
        }, 5000);
    });

    // Auto-submit search form on select change
    const filterSelects = document.querySelectorAll('#filter-form select');
    filterSelects.forEach(function(sel) {
        sel.addEventListener('change', function() {
            this.closest('form').submit();
        });
    });
});
