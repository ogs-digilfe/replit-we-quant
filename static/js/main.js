// Main JavaScript file for financial data portal

document.addEventListener('DOMContentLoaded', function() {
    // Initialize tooltips
    const tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    tooltipTriggerList.map(function (tooltipTriggerEl) {
        return new bootstrap.Tooltip(tooltipTriggerEl);
    });

    // Initialize popovers
    const popoverTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="popover"]'));
    popoverTriggerList.map(function (popoverTriggerEl) {
        return new bootstrap.Popover(popoverTriggerEl);
    });

    // Copy API key to clipboard
    const copyApiKeyBtn = document.getElementById('copy-api-key');
    if (copyApiKeyBtn) {
        copyApiKeyBtn.addEventListener('click', function() {
            const apiKeyEl = document.getElementById('api-key-display');
            if (apiKeyEl) {
                navigator.clipboard.writeText(apiKeyEl.textContent.trim())
                    .then(() => {
                        // Change button text temporarily
                        const originalText = copyApiKeyBtn.textContent;
                        copyApiKeyBtn.textContent = 'Copied!';
                        setTimeout(() => {
                            copyApiKeyBtn.textContent = originalText;
                        }, 2000);
                    })
                    .catch(err => {
                        console.error('Could not copy text: ', err);
                        alert('Failed to copy API key to clipboard');
                    });
            }
        });
    }

    // Confirm dialog for sensitive actions
    const confirmActionButtons = document.querySelectorAll('.confirm-action');
    confirmActionButtons.forEach(button => {
        button.addEventListener('click', function(e) {
            if (!confirm('Are you sure you want to perform this action?')) {
                e.preventDefault();
                return false;
            }
        });
    });

    // Filter tables
    const tableFilterInput = document.getElementById('table-search');
    if (tableFilterInput) {
        tableFilterInput.addEventListener('keyup', function() {
            const filterValue = this.value.toLowerCase();
            const table = document.querySelector('.filterable-table');
            const rows = table.querySelectorAll('tbody tr');
            
            rows.forEach(row => {
                const text = row.textContent.toLowerCase();
                row.style.display = text.includes(filterValue) ? '' : 'none';
            });
        });
    }

    // File download with API
    const apiDownloadForm = document.getElementById('api-download-form');
    if (apiDownloadForm) {
        apiDownloadForm.addEventListener('submit', function(e) {
            e.preventDefault();
            
            const fileId = this.querySelector('[name="file_id"]').value;
            const apiKey = this.querySelector('[name="api_key"]').value;
            const dateFrom = this.querySelector('[name="date_from"]').value;
            
            // Show loading indicator
            const loadingIndicator = document.getElementById('loading-indicator');
            const resultMessage = document.getElementById('download-result');
            
            if (loadingIndicator) loadingIndicator.classList.remove('d-none');
            if (resultMessage) {
                resultMessage.classList.add('d-none');
                resultMessage.textContent = '';
            }
            
            // Prepare headers
            const headers = new Headers();
            headers.append('X-API-Key', apiKey);
            
            // Build URL with optional date parameter
            let url = `/api/files/download/${fileId}`;
            if (dateFrom) {
                url += `?date_from=${dateFrom}`;
            }
            
            // Make API request
            fetch(url, {
                method: 'GET',
                headers: headers
            })
            .then(response => {
                if (!response.ok) {
                    return response.json().then(data => {
                        throw new Error(data.error || 'Download failed');
                    });
                }
                
                // Extract filename from content-disposition header
                const contentDisposition = response.headers.get('content-disposition');
                let filename = 'download.parquet';
                
                if (contentDisposition) {
                    const matches = /filename[^;=\n]*=((['"]).*?\2|[^;\n]*)/.exec(contentDisposition);
                    if (matches != null && matches[1]) {
                        filename = matches[1].replace(/['"]/g, '');
                    }
                }
                
                return response.blob().then(blob => {
                    // Create download link
                    const url = window.URL.createObjectURL(blob);
                    const a = document.createElement('a');
                    a.style.display = 'none';
                    a.href = url;
                    a.download = filename;
                    document.body.appendChild(a);
                    a.click();
                    window.URL.revokeObjectURL(url);
                    
                    if (resultMessage) {
                        resultMessage.textContent = `Download successful: ${filename}`;
                        resultMessage.classList.remove('d-none', 'text-danger');
                        resultMessage.classList.add('text-success');
                    }
                });
            })
            .catch(error => {
                if (resultMessage) {
                    resultMessage.textContent = `Error: ${error.message}`;
                    resultMessage.classList.remove('d-none', 'text-success');
                    resultMessage.classList.add('text-danger');
                }
                console.error('Download error:', error);
            })
            .finally(() => {
                if (loadingIndicator) loadingIndicator.classList.add('d-none');
            });
        });
    }

    // Toggle password visibility
    const passwordToggles = document.querySelectorAll('.password-toggle');
    passwordToggles.forEach(toggle => {
        toggle.addEventListener('click', function() {
            const passwordField = document.getElementById(this.dataset.target);
            if (passwordField) {
                if (passwordField.type === 'password') {
                    passwordField.type = 'text';
                    this.innerHTML = '<i class="fas fa-eye-slash"></i>';
                } else {
                    passwordField.type = 'password';
                    this.innerHTML = '<i class="fas fa-eye"></i>';
                }
            }
        });
    });
});
