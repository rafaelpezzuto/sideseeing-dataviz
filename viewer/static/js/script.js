        // --- Tabs Logic ---
        const TAB_STORAGE_KEY = 'sideseeing_active_tab';
        const STORAGE_VERSION_KEY = 'sideseeing_storage_version';
        const CURRENT_VERSION = '1.1';

        // Reset cache if version mismatch
        if (localStorage.getItem(STORAGE_VERSION_KEY) !== CURRENT_VERSION) {
            localStorage.clear();
            localStorage.setItem(STORAGE_VERSION_KEY, CURRENT_VERSION);
            console.log('Cache reset to version ' + CURRENT_VERSION);
        }

        function switchTab(tabName) {
            document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
            document.getElementById(`tab-btn-${tabName}`).classList.add('active');
            
            document.getElementById('panel-boxes').classList.add('hidden');
            document.getElementById('panel-masks').classList.add('hidden');
            document.getElementById(`panel-${tabName}`).classList.remove('hidden');
            
            localStorage.setItem(TAB_STORAGE_KEY, tabName);
        }

        function restoreTabState() {
            const savedTab = localStorage.getItem(TAB_STORAGE_KEY);
            if (savedTab) {
                const btn = document.getElementById(`tab-btn-${savedTab}`);
                // Verifica se o botão existe e não está desabilitado (ex: masks sem máscara)
                if (btn && !btn.disabled && !btn.classList.contains('cursor-not-allowed')) {
                    switchTab(savedTab);
                } else if (savedTab === 'masks') {
                    // Se estava em masks mas agora não pode, volta para boxes
                    switchTab('boxes');
                }
            }
        }

        // Filtro select
        function applyFilter(val) {
            const url = new URL(window.location.href);
            url.searchParams.set('class_name', val);
            url.searchParams.delete('image');
            url.searchParams.delete('index');
            window.location.href = url.toString();
        }

        function goToFrame(val) {
            const url = new URL(window.location.href);
            url.searchParams.set('index', val);
            url.searchParams.delete('image');
            window.location.href = url.toString();
        }

        function initFilterSelect() {
            // Legacy support or additional init if needed
        }

        // --- Storage Logic ---
        const STORAGE_KEY = 'sideseeing_hidden_layers';
        const MASK_STORAGE_KEY = 'sideseeing_hidden_mask_layers';
        const GLOBAL_SETTINGS_KEY = 'sideseeing_global_settings';

        function saveGlobalSettings() {
            const settings = {
                baseImg: document.getElementById('cb-base-img').checked,
                allBBoxes: document.getElementById('cb-all-bboxes').checked,
                maskMaster: document.getElementById('cb-mask').checked,
                maskOpacity: document.querySelector('input[type=range]')?.value || 40
            };
            localStorage.setItem(GLOBAL_SETTINGS_KEY, JSON.stringify(settings));
        }

        function restoreGlobalSettings() {
            const settings = JSON.parse(localStorage.getItem(GLOBAL_SETTINGS_KEY));
            if (settings) {
                if (settings.baseImg !== undefined) document.getElementById('cb-base-img').checked = settings.baseImg;
                if (settings.allBBoxes !== undefined) document.getElementById('cb-all-bboxes').checked = settings.allBBoxes;
                if (settings.maskMaster !== undefined) {
                    const cbMask = document.getElementById('cb-mask');
                    if (cbMask && !cbMask.disabled) cbMask.checked = settings.maskMaster;
                }
                if (settings.maskOpacity !== undefined) {
                    const range = document.querySelector('input[type=range]');
                    if (range) {
                        range.value = settings.maskOpacity;
                        document.getElementById('mask-opacity-label').innerText = settings.maskOpacity + '%';
                    }
                }
            }
        }

        function saveLayerState(classSlug, isVisible) {
            let hidden = JSON.parse(localStorage.getItem(STORAGE_KEY) || '[]');
            if (!isVisible) {
                if (!hidden.includes(classSlug)) hidden.push(classSlug);
            } else {
                hidden = hidden.filter(c => c !== classSlug);
            }
            localStorage.setItem(STORAGE_KEY, JSON.stringify(hidden));
        }

        function saveMaskLayerState(classSlug, isVisible) {
            let hidden = JSON.parse(localStorage.getItem(MASK_STORAGE_KEY) || '[]');
            if (!isVisible) {
                if (!hidden.includes(classSlug)) hidden.push(classSlug);
            } else {
                hidden = hidden.filter(c => c !== classSlug);
            }
            localStorage.setItem(MASK_STORAGE_KEY, JSON.stringify(hidden));
        }

        function restoreLayerState() {
            const hidden = JSON.parse(localStorage.getItem(STORAGE_KEY) || '[]');
            hidden.forEach(classSlug => {
                const checkbox = document.getElementById(`cb-${classSlug}`);
                if (checkbox) {
                    checkbox.checked = false;
                    toggleLayer(classSlug, false); 
                }
            });
        }

        function restoreMaskLayerState() {
            const hidden = JSON.parse(localStorage.getItem(MASK_STORAGE_KEY) || '[]');
            hidden.forEach(classSlug => {
                const checkbox = document.getElementById(`cb-mask-${classSlug}`);
                if (checkbox) {
                    checkbox.checked = false;
                }
            });
        }

        // --- BBox Logic ---
        function toggleLayer(classSlug, forceState = null) {
            const checkbox = document.getElementById(`cb-${classSlug}`);
            const isVisible = forceState !== null ? forceState : checkbox.checked;
            document.querySelectorAll(`.layer-${classSlug}`).forEach(el => el.style.display = isVisible ? 'block' : 'none');
            if (forceState === null) saveLayerState(classSlug, isVisible);
            calculateStats();
        }

        function toggleAllBboxes() {
            document.querySelectorAll('input[type="checkbox"][id^="cb-"]:not([id^="cb-mask-"]):not(#cb-base-img):not(#cb-all-bboxes):not(#cb-mask)').forEach(cb => cb.click());
        }

        function toggleAllBBoxLayer() {
            const master = document.getElementById('cb-all-bboxes');
            const svg = document.getElementById('svg-layer');
            if (svg) svg.style.opacity = master.checked ? '1' : '0';
            saveGlobalSettings();
        }

        // --- Mask Logic ---
        function toggleMaskMaster() {
            const img = document.getElementById('mask-layer');
            if(img) img.style.display = document.getElementById('cb-mask').checked ? 'block' : 'none';
            updateMaskURL();
            saveGlobalSettings();
        }
        
        function toggleBaseImage() {
            const base = document.getElementById('base-image');
            if(base) base.style.opacity = document.getElementById('cb-base-img').checked ? '1' : '0';
            saveGlobalSettings();
        }
        
        function updateMaskOpacity(val) {
            const img = document.getElementById('mask-layer');
            if(img) img.style.opacity = val / 100;
            document.getElementById('mask-opacity-label').innerText = val + '%';
            saveGlobalSettings();
        }

        function toggleMaskClass(slug) {
            const checkbox = document.getElementById(`cb-mask-${slug}`);
            if (checkbox) saveMaskLayerState(slug, checkbox.checked);
            updateMaskURL();
        }

        function toggleAllMasks() {
            document.querySelectorAll('input[type="checkbox"][id^="cb-mask-"]').forEach(cb => cb.click());
        }

        function updateMaskURL() {
            const img = document.getElementById('mask-layer');
            if(!img) return;
            const enabled = [];
            document.querySelectorAll('input[type="checkbox"][id^="cb-mask-"]').forEach(cb => {
                if(cb.checked) enabled.push(cb.id.replace('cb-mask-',''));
            });
            // CORREÇÃO: Sempre envia o parâmetro classes, mesmo vazio
            const params = new URLSearchParams();
            params.set('classes', enabled.join(','));
            
            img.src = `/mask_vis/${CONFIG.currentImg}?` + params.toString();
        }

        // --- Stats ---
        function calculateStats() {
            const counts = {};
            const bboxLayers = document.querySelectorAll('.bbox-layer');
            
            bboxLayers.forEach(el => {
                // Verifica visibilidade computada ou inline
                const style = window.getComputedStyle(el);
                if (style.display === 'none') return;

                const label = el.dataset.label || 'classe';
                // Tenta obter o slug da classe
                let slug = null;
                el.classList.forEach(cls => {
                    if(cls.startsWith('layer-')) {
                        slug = cls.replace('layer-', '');
                    }
                });

                if (slug) {
                    if(!counts[slug]) counts[slug] = {label, count:0};
                    counts[slug].count += 1;
                }
            });
            
            const total = Object.values(counts).reduce((a,b)=>a+b.count, 0);
            const totalEl = document.getElementById('stat-total');
            if(totalEl) totalEl.innerText = total;
            
            const list = document.getElementById('stat-list');
            if(!list) return;

            if(total === 0) { 
                list.innerHTML = '<div class="w-full text-center text-[10px] text-slate-600 italic">Vazio</div>'; 
                return; 
            }
            
            let html = '';
            Object.entries(counts).sort((a,b)=>b[1].count-a[1].count).forEach(([slug,obj]) => {
                // Tenta pegar cor do checkbox
                let color = '#94a3b8';
                const cb = document.getElementById(`cb-${slug}`);
                if(cb) {
                    const dot = cb.parentElement.querySelector('span[style*="background-color"]');
                    if(dot) color = dot.style.backgroundColor;
                }

                html += `
                <div class="px-2 py-1 bg-slate-900 rounded border border-slate-800 flex items-center gap-2 text-[10px]">
                    <span class="w-1.5 h-1.5 rounded-full" style="background-color: ${color}"></span>
                    <span class="text-slate-300 truncate max-w-[60px]" title="${obj.label}">${obj.label}</span>
                    <span class="font-bold text-white">${obj.count}</span>
                </div>`;
            });
            list.innerHTML = html;
        }

        // --- Hover Effects ---
        function setupHoverEffects() {
            // Quando passar o mouse no nome da classe na lista, realçar boxes correspondentes
            document.querySelectorAll('label[id^="cb-"]').forEach(label => {
                label.addEventListener('mouseenter', () => {
                    const slug = label.querySelector('input').id.replace('cb-', '');
                    document.querySelectorAll(`.layer-${slug} .bbox-rect`).forEach(rect => {
                        rect.style.strokeWidth = '4px';
                        rect.style.opacity = '1';
                    });
                });
                label.addEventListener('mouseleave', () => {
                    const slug = label.querySelector('input').id.replace('cb-', '');
                    document.querySelectorAll(`.layer-${slug} .bbox-rect`).forEach(rect => {
                        rect.style.strokeWidth = '';
                        rect.style.opacity = '';
                    });
                });
            });
        }

        function fixGalleryLayout() {
            // Esconde o separador se não houver botões de pulo
            const jumpContainer = document.querySelector('.flex.gap-1');
            const separator = document.querySelector('.w-px.h-3.bg-slate-800');
            if (jumpContainer && separator) {
                // Verifica se o container tem filhos visíveis (links)
                if (jumpContainer.children.length === 0) {
                    separator.style.display = 'none';
                    jumpContainer.style.display = 'none';
                }
            }
        }

        function init() {
            // if (typeof lucide !== 'undefined') lucide.createIcons();
            
            const baseImg = document.getElementById('base-image');
            const maskImg = document.getElementById('mask-layer');
            const promises = [];

            if (baseImg && !baseImg.complete) {
                promises.push(new Promise(resolve => {
                    baseImg.onload = resolve;
                    baseImg.onerror = resolve;
                }));
            }

            if (maskImg) {
                promises.push(new Promise(resolve => {
                    maskImg.onload = resolve;
                    maskImg.onerror = resolve;
                }));
            }

            restoreLayerState();
            restoreMaskLayerState();
            restoreGlobalSettings();
            restoreTabState();
            calculateStats();
            updateMaskURL();
            // toggleBaseImage(); // Removed to prevent premature showing
            initFilterSelect();
            setupHoverEffects();
            fixGalleryLayout();
            
            Promise.all(promises).then(() => {
                if (baseImg) baseImg.style.opacity = document.getElementById('cb-base-img').checked ? '1' : '0';
                if (maskImg) {
                    const val = document.querySelector('input[type=range]')?.value || 40;
                    maskImg.style.opacity = val / 100;
                    maskImg.style.display = document.getElementById('cb-mask').checked ? 'block' : 'none';
                }
                const svgLayer = document.getElementById('svg-layer');
                if (svgLayer) {
                    svgLayer.style.opacity = document.getElementById('cb-all-bboxes').checked ? '1' : '0';
                }
            });

            const thumbs = document.getElementById('thumbs-list');
            if(thumbs) {
                thumbs.addEventListener('wheel', (e) => {
                    if(e.deltaY !== 0) { e.preventDefault(); thumbs.scrollLeft += e.deltaY; }
                });
                setTimeout(() => document.getElementById('active-thumb')?.scrollIntoView({block:"center", inline:"center"}), 100);
            }
        }
        document.addEventListener('DOMContentLoaded', init);
