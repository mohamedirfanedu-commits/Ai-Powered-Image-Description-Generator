document.addEventListener('DOMContentLoaded', function() {
    const imageUpload = document.getElementById('image-upload');
    const fileNameSpan = document.getElementById('file-name');
    const queryButton = document.getElementById('query-button');
    const userQueryTextarea = document.getElementById('user-query-textarea');
    const queryResponseOutput = document.getElementById('query-response-output');
    const uploadedFilenameInput = document.getElementById('uploaded-filename-input');

    // 1. Display chosen file name
    if (imageUpload) {
        imageUpload.addEventListener('change', function() {
            if (this.files && this.files.length > 0) {
                fileNameSpan.textContent = this.files[0].name;
                // If a new file is chosen, disable the query button until it's generated
                if (queryButton) {
                    queryButton.setAttribute('disabled', 'true'); 
                }
                if (queryResponseOutput) {
                    queryResponseOutput.innerHTML = '';
                }
            } else {
                fileNameSpan.textContent = 'No file chosen';
            }
        });
    }

    // 2. Handle specific detail query via AJAX
    if (queryButton) {
        queryButton.addEventListener('click', async function() {
            const userQuery = userQueryTextarea.value.trim();
            const uploadedFilename = uploadedFilenameInput.value;

            if (!userQuery) {
                queryResponseOutput.innerHTML = '<span class="error-message">Please enter a question in the textbox.</span>';
                return;
            }
            if (!uploadedFilename) {
                queryResponseOutput.innerHTML = '<span class="error-message">Error: No image filename found. Please re-upload the image.</span>';
                return;
            }

            // Show loading indicator
            queryResponseOutput.innerHTML = '<em>Generating specific detail response...</em>'; 

            try {
                // Send the query and filename to the Flask endpoint
                const response = await fetch('/generate_detail', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                    },
                    body: JSON.stringify({
                        image_filename: uploadedFilename,
                        user_query: userQuery
                    }),
                });

                const data = await response.json();

                if (response.ok) {
                    // Display the successful response
                    queryResponseOutput.innerHTML = `
                        <p>
                            <strong>Your Query:</strong> ${userQuery}<br>
                            <strong>Response:</strong> ${data.response}
                        </p>
                    `;
                } else {
                    // Display error from the server
                    queryResponseOutput.innerHTML = `<span class="error-message">Server Error: ${data.error || 'Failed to get detail.'}</span>`;
                }
            } catch (error) {
                console.error('AJAX Error:', error);
                queryResponseOutput.innerHTML = `<span class="error-message">An network error occurred while fetching the detail.</span>`;
            }
        });
    }
});