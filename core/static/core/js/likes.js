document.addEventListener('DOMContentLoaded', function() {
    const metaCsrf = document.querySelector('meta[name="csrf-token"]');
    const csrfToken = metaCsrf ? metaCsrf.getAttribute('content') : '';

    window.addEventListener('pageshow', function(e) {
        if (e.persisted) {
            window.location.reload();
        }
    });

    function updateBadgeColor(el, score) {
        el.classList.remove('bg-success', 'bg-danger', 'bg-secondary');
        if (score > 0) el.classList.add('bg-success');
        else if (score < 0) el.classList.add('bg-danger');
        else el.classList.add('bg-secondary');
    }

    function updateButtonStates(container, userVote) {
        const allBtns = container.querySelectorAll('.like-btn');
        allBtns.forEach(function(b) {
            b.classList.remove('btn-success', 'btn-danger');
            b.classList.add('btn-outline-secondary');
        });
        if (userVote === 1) {
            const upBtn = container.querySelector('[data-value="1"]');
            if (upBtn) {
                upBtn.classList.remove('btn-outline-secondary');
                upBtn.classList.add('btn-success');
            }
        } else if (userVote === -1) {
            const downBtn = container.querySelector('[data-value="-1"]');
            if (downBtn) {
                downBtn.classList.remove('btn-outline-secondary');
                downBtn.classList.add('btn-danger');
            }
        }
    }

    function syncEveryInstanceOf(target, id, score, userVote) {
        document.querySelectorAll('[id="' + target + '-' + id + '-score"]').forEach(function(el) {
            el.textContent = score;
            updateBadgeColor(el, score);
            updateButtonStates(el.parentElement, userVote);
        });
    }

    document.querySelectorAll('.like-btn').forEach(function(btn) {
        btn.addEventListener('click', function() {
            if (btn.disabled) {
                window.location.href = '/login/?next=' + window.location.pathname;
                return;
            }
            const target = btn.dataset.target;
            const id = btn.dataset.id;
            const value = btn.dataset.value;
            const url = '/api/like/' + target + '/' + id + '/';

            fetch(url, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/x-www-form-urlencoded',
                    'X-CSRFToken': csrfToken,
                    'X-Requested-With': 'XMLHttpRequest'
                },
                body: 'value=' + value
            })
            .then(function(response) {
                if (response.status === 401) {
                    window.location.href = '/login/?next=' + window.location.pathname;
                    return Promise.reject('Не авторизован');
                }
                const ct = response.headers.get('Content-Type') || '';
                if (!ct.includes('application/json')) {
                    return Promise.reject('Сервер вернул не JSON (status ' + response.status + ')');
                }
                return response.json();
            })
            .then(function(data) {
                if (data && data.score !== undefined) {
                    syncEveryInstanceOf(target, id, data.score, data.user_vote || 0);
                }
            })
            .catch(function(err) {
                console.error('Like error:', err);
                alert('Не удалось изменить оценку. Попробуйте ещё раз.');
            });
        });
    });

    document.querySelectorAll('.correct-btn').forEach(function(btn) {
        btn.addEventListener('click', function() {
            const answerId = btn.dataset.answerId;
            const questionId = window.location.pathname.split('/')[2];
            const url = '/api/question/' + questionId + '/answer/' + answerId + '/correct/';

            fetch(url, {
                method: 'POST',
                headers: {
                    'X-CSRFToken': csrfToken,
                    'X-Requested-With': 'XMLHttpRequest'
                }
            })
            .then(function(response) {
                if (response.status === 401) {
                    window.location.href = '/login/?next=' + window.location.pathname;
                    return Promise.reject('Не авторизован');
                }
                const ct = response.headers.get('Content-Type') || '';
                if (!ct.includes('application/json')) {
                    return Promise.reject('Сервер вернул не JSON (status ' + response.status + ')');
                }
                return response.json();
            })
            .then(function(data) {
                if (data && data.success) {
                    window.location.reload();
                } else {
                    alert('Не удалось отметить ответ как правильный.');
                }
            })
            .catch(function(err) {
                console.error('Correct error:', err);
                alert('Не удалось отметить ответ как правильный. Попробуйте ещё раз.');
            });
        });
    });
});
