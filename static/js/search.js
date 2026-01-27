/**
 * APEX SEARCH ENGINE - Real-time Index Discovery
 */

let typingTimer;

function handleGlobalSearch(query) {
    clearTimeout(typingTimer);
    const results = document.getElementById('search-results');
    const content = document.getElementById('search-results-content');

    if (!query || query.trim().length === 0) {
        results.classList.add('opacity-0', 'invisible', 'translate-y-2');
        return;
    }

    window.setEngineLoading(true);
    typingTimer = setTimeout(() => executeSearch(query.trim()), 400);
}

async function executeSearch(query) {
    const datasetId = window.currentDatasetId || '';
    const content = document.getElementById('search-results-content');

    try {
        const res = await fetch(`/api/search/products?q=${encodeURIComponent(query)}&dataset_id=${datasetId}`);
        const data = await res.json();
        const items = data.results || [];

        if (items.length === 0) {
            content.innerHTML = `
                <div class="px-4 py-8 text-center">
                    <i class="fas fa-search-minus text-2xl text-slate-700 mb-2"></i>
                    <p class="text-xs font-bold text-slate-500 uppercase">No Matches Found</p>
                </div>
            `;
            window.setEngineLoading(false);
            return;
        }

        // Show results container
        const results = document.getElementById('search-results');
        results.classList.remove('opacity-0', 'invisible', 'translate-y-2');

        content.innerHTML = `
            <div class="max-h-[300px] overflow-y-auto space-y-1 p-1">
                ${items.map(item => `
                    <a href="/product/${encodeURIComponent(item.name)}?dataset_id=${datasetId}" 
                       class="flex items-center gap-3 p-3 hover:bg-white/5 rounded-xl transition-all group">
                        <div class="w-8 h-8 rounded-lg bg-teal-400/10 flex items-center justify-center text-teal-400 border border-teal-400/10">
                            <i class="fas fa-box text-[10px]"></i>
                        </div>
                        <div class="flex-1 min-w-0">
                            <p class="text-xs font-bold text-white truncate">${item.name}</p>
                            <p class="text-[9px] text-slate-500 font-bold uppercase tracking-tighter">Volume Index: €${(item.total_sales || 0).toLocaleString()}</p>
                        </div>
                        <i class="fas fa-arrow-right text-[10px] text-slate-700 group-hover:text-teal-400 transition-colors"></i>
                    </a>
                `).join('')}
            </div>
            <div class="p-2 border-t border-white/5 text-[9px] font-bold text-slate-600 text-center uppercase">
                Showing ${items.length} Intelligence Matches
            </div>
        `;
        window.setEngineLoading(false);
    } catch (err) {
        window.setEngineLoading(false);
        window.showNotification("Search engine interrupted. Scanning logic failed.", "Index Error", "error");
    }
}

// Close search results when clicking outside
document.addEventListener('mousedown', (e) => {
    const container = document.getElementById('search-container');
    const results = document.getElementById('search-results');
    if (container && !container.contains(e.target)) {
        results?.classList.add('opacity-0', 'invisible', 'translate-y-2');
    }
});
