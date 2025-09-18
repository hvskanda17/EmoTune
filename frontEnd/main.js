document.addEventListener('DOMContentLoaded', () => {
    const recommendations = {
        Happy: {
            songs: [
                { title: 'Good as Hell', artist: 'Lizzo' },
                { title: 'Walking on Sunshine', artist: 'Katrina & The Waves' },
                { title: 'Happy', artist: 'Pharrell Williams' },
            ],
        },
        Sad: {
            songs: [
                { title: 'Someone Like You', artist: 'Adele' },
                { title: 'Hallelujah', artist: 'Jeff Buckley' },
            ],
        },
        Motivated: {
            songs: [
                { title: 'Eye of the Tiger', artist: 'Survivor' },
                { title: 'Stronger', artist: 'Kanye West' },
            ],
        },
        Relaxed: {
            songs: [
                { title: 'Weightless', artist: 'Marconi Union' },
                { title: 'Clair de Lune', artist: 'Claude Debussy' },
            ],
        },
        Angry: {
            songs: [
                { title: 'Bohemian Rhapsody', artist: 'Queen' },
                { title: 'Killing in the Name', artist: 'Rage Against The Machine' },
            ],
        },
    };

    const emotionToQuoteTag = {
        Happy: 'happiness',
        Sad: 'sadness',
        Motivated: 'inspirational',
        Relaxed: 'wisdom',
        Angry: 'life', // Fallback tag
    };

    const emotionGrid = document.querySelector('.emotion-grid');
    const toggleButtons = document.querySelector('.toggle-buttons');
    const recommendationSection = document.getElementById('recommendation-section');

    let currentEmotion = null;
    let currentType = 'songs';

    emotionGrid.addEventListener('click', (e) => {
        if (e.target.classList.contains('emotion-btn')) {
            currentEmotion = e.target.dataset.emotion;
            updateActiveEmotion(e.target);
            renderRecommendations();
        }
    });

    toggleButtons.addEventListener('click', (e) => {
        if (e.target.classList.contains('toggle-btn')) {
            currentType = e.target.dataset.type;
            updateActiveToggle(e.target);
            renderRecommendations();
        }
    });

    recommendationSection.addEventListener('click', (e) => {
        if (e.target.classList.contains('save-btn')) {
            alert('Saved items will appear here later.');
        }
    });

    async function getQuotes(emotion) {
        const tag = emotionToQuoteTag[emotion] || 'inspirational';
        try {
            const response = await fetch(`https://api.quotable.io/quotes/random?tags=${tag}&limit=5`);
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }
            const data = await response.json();
            return data.map(quote => ({ text: quote.content, author: quote.author }));
        } catch (error) {
            console.error("Could not fetch quotes:", error);
            return null;
        }
    }

    const camPreview = document.getElementById('camPreview');
    const camCanvas = document.getElementById('camCanvas');
    const detectBtn = document.getElementById('detectEmotionBtn');
    const startLiveBtn = document.getElementById('startLiveBtn');
    const stopLiveBtn = document.getElementById('stopLiveBtn');
    const detectedEl = document.getElementById('detectedEmotion');
    let liveInterval = null;

    async function ensureCamera() {
        if (!camPreview.srcObject) {
            try {
                const stream = await navigator.mediaDevices.getUserMedia({ video: true });
                camPreview.srcObject = stream;
            } catch (e) {
                console.error('Camera error:', e);
                alert('Camera permission denied or unavailable.');
                throw e;
            }
        }
    }

    async function captureImageDataURL() {
        await ensureCamera();
        const ctx = camCanvas.getContext('2d');
        ctx.drawImage(camPreview, 0, 0, camCanvas.width, camCanvas.height);
        return camCanvas.toDataURL('image/jpeg');
    }

    async function fetchRecommendationsForEmotion(emotion) {
        const res = await fetch(`/api/emotion/${encodeURIComponent(emotion)}`);
        if (!res.ok) throw new Error('Failed to fetch recommendations');
        const data = await res.json();
        return data;
    }

    function renderItems(items, type) {
        recommendationSection.innerHTML = '';
        if (!items || items.length === 0) {
            recommendationSection.innerHTML = '<p class="placeholder">No recommendations for this mood yet.</p>';
            return;
        }
        items.forEach(item => {
            const el = document.createElement('div');
            el.classList.add('recommendation-item');
            el.innerHTML = `
                <div>
                    <h3>${item.title || item.text}</h3>
                    <p>${item.artist || item.author || ''}</p>
                    ${item.url ? `<a href="${item.url}" target="_blank">Open</a>` : ''}
                </div>
                <button class="save-btn">Save</button>
            `;
            recommendationSection.appendChild(el);
        });
    }

    async function renderRecommendations() {
        if (!currentEmotion) return;
        recommendationSection.innerHTML = '<p class="placeholder">Loading...</p>';
        try {
            const data = await fetchRecommendationsForEmotion(currentEmotion);
            const items = currentType === 'songs' ? data.songs : data.quotes;
            renderItems(items, currentType);
        } catch (e) {
            console.error(e);
            recommendationSection.innerHTML = '<p class="placeholder">Failed to load. Try again.</p>';
        }
    }

    if (detectBtn) {
        detectBtn.addEventListener('click', async () => {
            try {
                detectedEl.textContent = 'Detecting...';
                const dataUrl = await captureImageDataURL();
                const res = await fetch('/api/face_emotion_image', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ image: dataUrl })
                });
                const data = await res.json();
                if (data.error) throw new Error(data.error);
                currentEmotion = data.detected_emotion; // Already title-cased mapping on backend
                detectedEl.textContent = `Detected emotion: ${currentEmotion}`;
                // Default to songs view
                currentType = 'songs';
                document.querySelectorAll('.toggle-btn').forEach(btn => btn.classList.remove('active'));
                document.querySelector('.toggle-btn[data-type="songs"]').classList.add('active');
                renderRecommendations();
            } catch (e) {
                console.error(e);
                detectedEl.textContent = 'Failed to detect emotion.';
            }
        });
    }

    async function detectOnceAndRender() {
        const dataUrl = await captureImageDataURL();
        const res = await fetch('/api/face_emotion_image', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ image: dataUrl })
        });
        const data = await res.json();
        if (data.error) throw new Error(data.error);
        currentEmotion = data.detected_emotion;
        detectedEl.textContent = `Detected emotion: ${currentEmotion}`;
        currentType = 'songs';
        document.querySelectorAll('.toggle-btn').forEach(btn => btn.classList.remove('active'));
        document.querySelector('.toggle-btn[data-type="songs"]').classList.add('active');
        await renderRecommendations();
    }

    if (startLiveBtn && stopLiveBtn) {
        startLiveBtn.addEventListener('click', async () => {
            try {
                startLiveBtn.disabled = true;
                stopLiveBtn.disabled = false;
                await ensureCamera();
                // Detect every 3 seconds
                liveInterval = setInterval(() => {
                    detectOnceAndRender().catch(err => console.warn('live detect err', err));
                }, 3000);
                // Kick off immediately
                detectOnceAndRender().catch(() => {});
            } catch (e) {
                startLiveBtn.disabled = false;
                stopLiveBtn.disabled = true;
            }
        });
        stopLiveBtn.addEventListener('click', () => {
            stopLiveBtn.disabled = true;
            startLiveBtn.disabled = false;
            if (liveInterval) {
                clearInterval(liveInterval);
                liveInterval = null;
            }
        });
    }

    function updateActiveEmotion(activeButton) {
        document.querySelectorAll('.emotion-btn').forEach(btn => btn.classList.remove('active'));
        activeButton.classList.add('active');
    }

    function updateActiveToggle(activeButton) {
        document.querySelectorAll('.toggle-btn').forEach(btn => btn.classList.remove('active'));
        activeButton.classList.add('active');
    }
});