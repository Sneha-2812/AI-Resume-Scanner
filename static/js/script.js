document.addEventListener('DOMContentLoaded', function() {
    // Mobile Menu Toggle
    const menuToggle = document.getElementById('mobile-menu');
    const navLinks = document.querySelector('.nav-links');
    if(menuToggle) {
        menuToggle.addEventListener('click', () => {
            navLinks.classList.toggle('active');
        });
    }

    // Auto-hide Toasts after 5 seconds
    const toasts = document.querySelectorAll('.toast');
    toasts.forEach(toast => {
        setTimeout(() => {
            toast.style.opacity = '0';
            setTimeout(() => toast.remove(), 300);
        }, 5000);
    });

    // Form Spinners
    const addSpinner = (formId, btnId, spinnerId) => {
        const form = document.getElementById(formId);
        if(form) {
            form.addEventListener('submit', function(e) {
                // simple check for required fields before spinning
                if(form.checkValidity()) {
                    const btn = document.getElementById(btnId);
                    const spinner = document.getElementById(spinnerId);
                    const btnText = btn.querySelector('.btn-text');
                    
                    btn.disabled = true;
                    btnText.style.opacity = '0.7';
                    spinner.classList.remove('d-none');
                }
            });
        }
    };

    addSpinner('loginForm', 'loginBtn', 'loginSpinner');
    addSpinner('registerForm', 'registerBtn', 'registerSpinner');
    addSpinner('uploadForm', 'scanBtn', 'scanSpinner');

    // Drag and Drop Logic
    const dropZone = document.getElementById('dropZone');
    const fileInput = document.getElementById('fileInput');
    const fileDisplay = document.getElementById('fileDisplay');
    const fileName = document.getElementById('fileName');
    const removeFileBtn = document.getElementById('removeFileBtn');
    const scanBtn = document.getElementById('scanBtn');
    const jobSelect = document.getElementById('job_id');

    const checkUploadReady = () => {
        if(fileInput && fileInput.files.length > 0 && jobSelect && jobSelect.value) {
            scanBtn.disabled = false;
        } else if (scanBtn) {
            scanBtn.disabled = true;
        }
    };

    if (jobSelect) {
        jobSelect.addEventListener('change', checkUploadReady);
    }

    if(dropZone && fileInput) {
        // Prevent default drag behaviors
        ['dragenter', 'dragover', 'dragleave', 'drop'].forEach(eventName => {
            dropZone.addEventListener(eventName, preventDefaults, false);
            document.body.addEventListener(eventName, preventDefaults, false);
        });

        // Highlight drop zone when item is dragged over it
        ['dragenter', 'dragover'].forEach(eventName => {
            dropZone.addEventListener(eventName, highlight, false);
        });

        ['dragleave', 'drop'].forEach(eventName => {
            dropZone.addEventListener(eventName, unhighlight, false);
        });

        // Handle dropped files
        dropZone.addEventListener('drop', handleDrop, false);

        // Handle click to open file dialog
        dropZone.addEventListener('click', () => {
            fileInput.click();
        });

        // Handle file selection
        fileInput.addEventListener('change', handleFiles);

        removeFileBtn.addEventListener('click', () => {
            fileInput.value = ''; // Clear input
            fileDisplay.classList.add('d-none');
            dropZone.style.display = 'block';
            checkUploadReady();
        });
    }

    function preventDefaults(e) {
        e.preventDefault();
        e.stopPropagation();
    }

    function highlight(e) {
        dropZone.classList.add('dragover');
    }

    function unhighlight(e) {
        dropZone.classList.remove('dragover');
    }

    function handleDrop(e) {
        const dt = e.dataTransfer;
        const files = dt.files;
        
        if(files.length) {
            fileInput.files = files; // Assign files to input
            handleFiles();
        }
    }

    function handleFiles() {
        if(fileInput.files.length > 0) {
            const file = fileInput.files[0];
            const ext = file.name.split('.').pop().toLowerCase();
            
            if(['pdf', 'docx', 'txt'].includes(ext)) {
                fileName.textContent = file.name;
                dropZone.style.display = 'none';
                fileDisplay.classList.remove('d-none');
                checkUploadReady();
            } else {
                alert('Invalid file format. Please upload a PDF, DOCX, or TXT file.');
                fileInput.value = '';
            }
        }
    }
});
