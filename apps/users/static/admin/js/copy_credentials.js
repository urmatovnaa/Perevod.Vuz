(function () {
    if (window.__perevodCopyCredentialsInit) {
        return;
    }
    window.__perevodCopyCredentialsInit = true;

    const TOAST_TEXT = 'Скопировано в буфер обмена';
    const TOAST_DURATION_MS = 3000;

    function showCopiedToast() {
        const existing = document.getElementById('perevod-copy-credentials-toast');
        if (existing) {
            existing.remove();
        }

        const toast = document.createElement('div');
        toast.id = 'perevod-copy-credentials-toast';
        toast.setAttribute('role', 'status');
        toast.textContent = TOAST_TEXT;
        Object.assign(toast.style, {
            position: 'fixed',
            top: '16px',
            left: '50%',
            transform: 'translateX(-50%)',
            zIndex: '99999',
            padding: '10px 16px',
            borderRadius: '6px',
            backgroundColor: '#dcfce7',
            color: '#15803d',
            fontSize: '14px',
            fontWeight: '600',
            lineHeight: '1.4',
            boxShadow: '0 10px 15px -3px rgba(0, 0, 0, 0.15)',
            pointerEvents: 'none',
        });
        document.body.appendChild(toast);

        window.setTimeout(function () {
            toast.remove();
        }, TOAST_DURATION_MS);
    }

    function copyText(text) {
        if (navigator.clipboard && window.isSecureContext) {
            return navigator.clipboard.writeText(text);
        }

        return new Promise(function (resolve, reject) {
            const textarea = document.createElement('textarea');
            textarea.value = text;
            textarea.setAttribute('readonly', '');
            textarea.style.position = 'absolute';
            textarea.style.left = '-9999px';
            document.body.appendChild(textarea);
            textarea.select();
            try {
                const copied = document.execCommand('copy');
                if (copied) {
                    resolve();
                } else {
                    reject(new Error('execCommand copy failed'));
                }
            } catch (error) {
                reject(error);
            } finally {
                document.body.removeChild(textarea);
            }
        });
    }

    document.addEventListener('click', function (event) {
        const target = event.target.closest('.js-copy-credentials');
        if (!target) {
            return;
        }

        const text = target.dataset.copyText;
        if (!text) {
            return;
        }

        event.preventDefault();
        copyText(text).finally(function () {
            showCopiedToast();
        });
    });
})();
