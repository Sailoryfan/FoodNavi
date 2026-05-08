/* ============================================
   知食方舟 - App Controller
   Single-page app with hash routing
   ============================================ */

(function () {
    'use strict';

    // ---- Configuration ----
    const API_BASE = 'http://localhost:8000';
    const FOOD_EMOJIS = ['🍳', '🥘', '🍜', '🍲', '🥗', '🍰', '🍛', '🍝', '🥩', '🥦', '🍕', '🍔', '🌮', '🥡', '🍣', '🍤', '🥣', '🥤', '🧃', '🍰', '🥧', '🍮'];

    // ---- State ----
    const state = {
        currentTab: 'home',
        currentSubTab: 'clear-fridge',
        recipePage: 1,
        recipePageSize: 20,
        recipeCategory: '',
        recipeKeyword: '',
        timeCategory: '',
        currentRecipe: null,
        recipesTotal: 0,
        fridgeIngredients: [],
        shoppingList: null,
        weeklyPlan: null,
        preferences: null,
    };

    // ---- DOM References ----
    const $ = (sel, ctx) => (ctx || document).querySelector(sel);
    const $$ = (sel, ctx) => [...(ctx || document).querySelectorAll(sel)];

    // ---- Utility Functions ----

    function showLoading() {
        $('#loading-overlay').classList.remove('hidden');
    }

    function hideLoading() {
        $('#loading-overlay').classList.add('hidden');
    }

    function showToast(message, type = 'info', duration = 2500) {
        const toast = $('#toast');
        toast.textContent = message;
        toast.className = 'toast show ' + type;
        clearTimeout(toast._timer);
        toast._timer = setTimeout(() => {
            toast.className = 'toast hidden';
        }, duration);
    }

    function getFoodEmoji(name) {
        // Simple hash-based emoji selection for consistency
        if (!name) return FOOD_EMOJIS[0];
        let hash = 0;
        for (let i = 0; i < name.length; i++) {
            hash = ((hash << 5) - hash) + name.charCodeAt(i);
            hash |= 0;
        }
        return FOOD_EMOJIS[Math.abs(hash) % FOOD_EMOJIS.length];
    }

    function getGreeting() {
        const h = new Date().getHours();
        if (h < 6) return '夜深了，来点暖胃的?';
        if (h < 9) return '早安! 吃点好的开始新的一天';
        if (h < 11) return '上午好! 想好吃什么了吗?';
        if (h < 13) return '中午好! 午餐时间到';
        if (h < 17) return '下午好! 来杯下午茶?';
        if (h < 19) return '傍晚好! 准备晚餐吧';
        if (h < 21) return '晚上好! 夜宵要不要来点?';
        return '夜深了，注意早点休息哦';
    }

    async function apiGet(path) {
        try {
            const resp = await fetch(API_BASE + path);
            if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
            const json = await resp.json();
            if (json.code !== 0) throw new Error(json.message || '请求失败');
            return json.data;
        } catch (err) {
            console.error('API GET error:', path, err);
            throw err;
        }
    }

    async function apiPost(path, body) {
        try {
            const resp = await fetch(API_BASE + path, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(body),
            });
            if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
            const json = await resp.json();
            if (json.code !== 0) throw new Error(json.message || '请求失败');
            return json.data;
        } catch (err) {
            console.error('API POST error:', path, err);
            throw err;
        }
    }

    async function apiPut(path, body) {
        try {
            const resp = await fetch(API_BASE + path, {
                method: 'PUT',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(body),
            });
            if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
            const json = await resp.json();
            if (json.code !== 0) throw new Error(json.message || '请求失败');
            return json.data;
        } catch (err) {
            console.error('API PUT error:', path, err);
            throw err;
        }
    }

    async function apiDelete(path) {
        try {
            const resp = await fetch(API_BASE + path, { method: 'DELETE' });
            if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
            const json = await resp.json();
            if (json.code !== 0) throw new Error(json.message || '请求失败');
            return json.data;
        } catch (err) {
            console.error('API DELETE error:', path, err);
            throw err;
        }
    }

    // ---- Recipe Card Renderer ----

    function renderRecipeCard(recipe) {
        const emoji = getFoodEmoji(recipe.name);
        const difficulty = recipe.difficulty || 1;
        const stars = '★'.repeat(difficulty) + '☆'.repeat(3 - difficulty);
        const difficultyLabel = difficulty === 1 ? '简单' : difficulty === 2 ? '中等' : '困难';
        const cookTime = recipe.cook_time_min || recipe.cook_time || recipe.cookTime || 0;
        let timeLabel = '';
        if (cookTime > 0 && cookTime <= 15) timeLabel = '⚡';
        else if (cookTime > 15 && cookTime <= 30) timeLabel = '🍳';
        else if (cookTime > 30 && cookTime <= 60) timeLabel = '🍲';
        else if (cookTime > 60) timeLabel = '👨‍🍳';
        const spicyLevel = recipe.spicy_level || recipe.spicyLevel || 0;
        const spicy = spicyLevel > 0 ? '🌶'.repeat(Math.min(spicyLevel, 3)) : '';
        const categories = recipe.categories || recipe.category ? [recipe.category] : [];
        const isForChildren = recipe.suitable_for_children || recipe.is_for_children;
        const isForElderly = recipe.suitable_for_elderly || recipe.is_for_elderly;

        let badges = '';
        if (spicy) badges += `<span class="badge badge-spicy">${spicy}</span>`;
        if (isForChildren) badges += `<span class="badge badge-child">儿童</span>`;
        if (isForElderly) badges += `<span class="badge badge-elder">老人</span>`;

        const matchPercent = recipe._matchPercent;
        if (matchPercent !== undefined) {
            badges += `<span class="badge badge-match">${matchPercent}% 匹配</span>`;
        }

        return `
            <div class="recipe-card" data-id="${recipe.id}">
                <div class="recipe-card-img">${emoji}</div>
                <div class="recipe-card-body">
                    <div class="recipe-card-name">${escapeHtml(recipe.name)}</div>
                    <div class="recipe-card-meta">
                        <span class="cook-time">${timeLabel} ${escapeHtml(String(cookTime))}分钟</span>
                        <span class="difficulty" style="color: var(--primary)">${stars} ${difficultyLabel}</span>
                    </div>
                    ${badges ? `<div class="recipe-card-badges">${badges}</div>` : ''}
                </div>
            </div>
        `;
    }

    function escapeHtml(text) {
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }

    function processMarkdown(text) {
        if (!text || typeof text !== 'string') return '';
        let html = escapeHtml(text);
        // Markdown 链接 [text](path.md) -> 可点击技巧链接
        html = html.replace(/\[([^\]]+)\]\(([^)]*?)([^/]+)\.md\)/g, (match, label, dir, filename) => {
            return `<a href="javascript:void(0)" class="tip-link" data-tip="${filename}">${label}</a>`;
        });
        // 外部链接 [text](http...)
        html = html.replace(/\[([^\]]+)\]\((https?:\/\/[^)]+)\)/g, '<a href="$2" target="_blank" rel="noopener">$1</a>');
        // 去除图片引用 ![alt](path)
        html = html.replace(/!\[.*?\]\(.*?\)/g, '');
        // 粗体 **text**
        html = html.replace(/\*\*([^*]+)\*\*/g, '<b>$1</b>');
        // 斜体 *text*
        html = html.replace(/(?<!\*)\*([^*]+)\*(?!\*)/g, '<i>$1</i>');
        // 行内代码 `text`
        html = html.replace(/`([^`]+)`/g, '<code>$1</code>');
        // 清理多余空格
        html = html.replace(/\s{2,}/g, ' ').trim();
        return html;
    }

    // ---- Tab Navigation ----

    function switchTab(tabName) {
        state.currentTab = tabName;

        // Update tab buttons
        $$('.tab-item').forEach(btn => {
            btn.classList.toggle('active', btn.dataset.tab === tabName);
        });

        // Show corresponding page
        $$('.page').forEach(page => page.classList.remove('active'));

        if (tabName === 'recipes') {
            // If we have a detail view open, keep it; otherwise show list
            if ($('#page-recipe-detail').classList.contains('active')) return;
            $('#page-recipes').classList.add('active');
        } else {
            $('#page-recipe-detail').classList.remove('active');
            const pageEl = $(`#page-${tabName}`);
            if (pageEl) pageEl.classList.add('active');
        }

        // Load data for the tab
        loadTabData(tabName);
    }

    async function loadTabData(tabName) {
        switch (tabName) {
            case 'home':
                await loadDailyRecommendations();
                break;
            case 'recipes':
                if ($('#recipe-grid').children.length === 0) {
                    await loadRecipes(true);
                }
                break;
            case 'assistant':
                // Sub-tab data loaded on demand
                break;
            case 'profile':
                await loadPreferences();
                break;
        }
    }

    // ---- Sub-tab Navigation (Assistant) ----

    function switchSubTab(subtabName) {
        state.currentSubTab = subtabName;
        $$('.sub-tab').forEach(btn => {
            btn.classList.toggle('active', btn.dataset.subtab === subtabName);
        });
        $$('.subtab-content').forEach(el => el.classList.remove('active'));
        $(`#subtab-${subtabName}`).classList.add('active');

        // Load data for sub-tab
        if (subtabName === 'shopping' && !state.shoppingList) {
            // Shopping list is generated from recipe detail or recipe IDs
        }
        if (subtabName === 'weekly') {
            loadWeeklyPlan();
        }
        if (subtabName === 'knowledge') {
            loadKnowledge();
        }
    }

    // ---- Home Tab: Daily Recommendations ----

    function getMealOrder() {
        const h = new Date().getHours();
        if (h >= 5 && h < 10) return ['breakfast', 'lunch', 'dinner'];
        if (h >= 10 && h < 14) return ['lunch', 'dinner', 'breakfast'];
        if (h >= 14 && h < 18) return ['dinner', 'breakfast', 'lunch'];
        return ['dinner', 'breakfast', 'lunch'];
    }

    function reorderMealSections() {
        const order = getMealOrder();
        const container = $('#daily-recommendations');
        order.forEach(meal => {
            const el = $(`#section-${meal}`);
            if (el) container.appendChild(el);
        });
    }

    async function loadSingleMeal(mealType) {
        const container = $(`#recipes-${mealType}`);
        if (!container) return;
        container.innerHTML = Array(3).fill(0).map(() =>
            '<div class="skeleton skeleton-card"></div>'
        ).join('');
        try {
            const data = await apiGet(`/api/recommend/daily?meal_type=${mealType}&count=3`);
            const recipes = Array.isArray(data) ? data : (data.recipes || data.items || []);
            if (recipes.length > 0) {
                container.innerHTML = recipes.map(r => renderRecipeCard(r)).join('');
            } else {
                container.innerHTML = '<p style="color:var(--gray-500);font-size:13px;padding:12px 0;">暂无推荐</p>';
            }
        } catch (err) {
            container.innerHTML = '<p style="color:var(--gray-500);font-size:13px;padding:12px 0;">加载失败</p>';
        }
    }

    async function loadDailyRecommendations() {
        $('#greeting-text').textContent = getGreeting();
        reorderMealSections();
        await Promise.all([
            loadSingleMeal('breakfast'),
            loadSingleMeal('lunch'),
            loadSingleMeal('dinner'),
        ]);
    }

    // ---- Recipes Tab: Load & Search ----

    async function loadRecipes(reset = false) {
        if (reset) {
            state.recipePage = 1;
            $('#recipe-grid').innerHTML = '';
        }

        const grid = $('#recipe-grid');

        // Show loading indicators
        if (state.recipePage === 1) {
            grid.innerHTML = Array(6).fill(0).map(() =>
                '<div class="skeleton" style="height:200px;border-radius:var(--radius-md);"></div>'
            ).join('');
        }

        try {
            let url = `/api/recipes?page=${state.recipePage}&page_size=${state.recipePageSize}`;
            if (state.recipeCategory) {
                url += `&category=${encodeURIComponent(state.recipeCategory)}`;
            }
            if (state.recipeKeyword) {
                url += `&keyword=${encodeURIComponent(state.recipeKeyword)}`;
            }
            if (state.timeCategory) {
                url += `&time_category=${encodeURIComponent(state.timeCategory)}`;
            }

            const data = await apiGet(url);
            const recipes = data.items || data.recipes || data || [];
            state.recipesTotal = data.total || recipes.length;

            if (state.recipePage === 1) {
                grid.innerHTML = '';
            }

            if (recipes.length === 0 && state.recipePage === 1) {
                $('#recipe-empty').classList.remove('hidden');
                $('#load-more').classList.add('hidden');
            } else {
                $('#recipe-empty').classList.add('hidden');
                recipes.forEach(recipe => {
                    grid.insertAdjacentHTML('beforeend', renderRecipeCard(recipe));
                });

                // Show load more if there might be more
                const totalLoaded = grid.children.length;
                if (totalLoaded < state.recipesTotal) {
                    $('#load-more').classList.remove('hidden');
                } else {
                    $('#load-more').classList.add('hidden');
                }
            }
        } catch (err) {
            if (state.recipePage === 1) {
                grid.innerHTML = '';
                $('#recipe-empty').classList.remove('hidden');
            }
            showToast('菜谱加载失败', 'error');
        }
    }

    // ---- Recipe Detail ----

    async function showRecipeDetail(recipeId) {
        showLoading();
        try {
            const recipe = await apiGet(`/api/recipes/${recipeId}`);
            renderRecipeDetail(recipe);

            // Show detail page
            $$('.page').forEach(p => p.classList.remove('active'));
            $('#page-recipe-detail').classList.add('active');
        } catch (err) {
            showToast('菜谱详情加载失败', 'error');
        } finally {
            hideLoading();
        }
    }

    // ---- Steps Renderer ----

    function renderSteps(steps) {
        if (!steps || !steps.length) return '<p class="no-steps">暂无步骤</p>';
        return steps.map((s, i) => {
            const num = s.step || (i + 1);
            const desc = s.desc || s.description || s.做法 || s.text || s.content || '';
            const processed = typeof desc === 'string' ? processMarkdown(desc) : escapeHtml(JSON.stringify(desc));
            if (!processed.trim()) return '';
            return `
                <div class="step-item">
                    <div class="step-number">${num}</div>
                    <div class="step-text">${processed}</div>
                </div>
            `;
        }).filter(Boolean).join('');
    }

    // ---- Servings Selector Renderer (Task 6) ----

    function renderServingsSelector(defaultServings) {
        return `
            <div class="servings-selector">
                <span class="servings-label">用餐人数：</span>
                <div class="servings-btns">
                    <button class="servings-btn" data-n="-1">−</button>
                    <span class="servings-num" id="servings-num">${defaultServings || 2}</span>
                    <button class="servings-btn" data-n="1">+</button>
                    <span class="servings-unit">人份</span>
                </div>
            </div>
        `;
    }

    function renderIngredients(ingredients, servings, defaultServings) {
        if (!ingredients || !ingredients.length) return '<p>暂无食材信息</p>';
        const ratio = servings / (defaultServings || 2);
        return `
            <div class="ingredients-grid">
                ${ingredients.map(ing => {
                    const name = typeof ing === 'string' ? ing : (ing.name || '');
                    const amount = typeof ing === 'object' ? (ing.amount || ing.quantity || null) : null;
                    const unit = typeof ing === 'object' ? (ing.unit || '') : '';
                    let displayAmount = '';
                    if (amount !== null && amount !== undefined && amount > 0) {
                        const scaled = Math.round(amount * ratio * 10) / 10;
                        displayAmount = `${scaled}${unit}`;
                    } else {
                        displayAmount = unit || '适量';
                    }
                    return `
                        <div class="ingredient-item">
                            <span class="ing-name">${escapeHtml(name)}</span>
                            <span class="ing-amount">${escapeHtml(displayAmount)}</span>
                        </div>
                    `;
                }).join('')}
            </div>
        `;
    }

    // ---- Recipe Detail ----

    function renderRecipeDetail(recipe) {
        const emoji = getFoodEmoji(recipe.name);
        const difficulty = recipe.difficulty || 1;
        const stars = '★'.repeat(difficulty) + '☆'.repeat(3 - difficulty);
        const difficultyLabel = difficulty === 1 ? '简单' : difficulty === 2 ? '中等' : '困难';
        const cookTime = recipe.cook_time_min || recipe.cook_time || recipe.cookTime || 0;
        let timeLabel = '';
        if (cookTime > 0 && cookTime <= 15) timeLabel = '⚡';
        else if (cookTime > 15 && cookTime <= 30) timeLabel = '🍳';
        else if (cookTime > 30 && cookTime <= 60) timeLabel = '🍲';
        else if (cookTime > 60) timeLabel = '👨‍🍳';
        const defaultServings = recipe.default_servings || recipe.servings || 2;
        const spicyLevel = recipe.spicy_level || recipe.spicyLevel || 0;
        const categories = recipe.categories || (recipe.category ? [recipe.category] : []);
        const ingredients = recipe.ingredients || [];
        const steps = recipe.steps || [];

        // Store recipe for servings scaling
        state.currentRecipe = recipe;

        $('#detail-title').textContent = recipe.name;

        const detailHtml = `
            <div class="detail-hero">${emoji}</div>
            <div class="detail-info">
                <h2 class="detail-name">${escapeHtml(recipe.name)}</h2>
                ${categories.length > 0 ? `
                    <div class="detail-tags">
                        ${categories.map(c => `<span class="detail-tag">${escapeHtml(String(c))}</span>`).join('')}
                    </div>
                ` : ''}
                <div class="detail-meta-row">
                    <span class="detail-meta-item">${timeLabel} ${escapeHtml(String(cookTime))}分钟</span>
                    <span class="detail-meta-item" style="color:var(--primary)">${stars} ${difficultyLabel}</span>
                    ${spicyLevel > 0 ? `<span class="detail-meta-item">🌶 ${'🌶'.repeat(Math.min(spicyLevel - 1, 2))}</span>` : ''}
                </div>
                <div class="time-feedback-row">
                    <button class="btn-time-feedback" onclick="app.showTimeFeedback(${recipe.id})">⏱ 时间不准？</button>
                    <div id="time-feedback-area"></div>
                </div>
            </div>

            ${renderServingsSelector(defaultServings)}

            ${ingredients.length > 0 ? `
                <div class="detail-section">
                    <h3 class="detail-section-title">🥬 食材清单</h3>
                    <div id="ingredients-container">
                        ${renderIngredients(ingredients, defaultServings, defaultServings)}
                    </div>
                </div>
            ` : ''}

            ${steps.length > 0 ? `
                <div class="detail-section">
                    <h3 class="detail-section-title">👨‍🍳 烹饪步骤</h3>
                    ${renderSteps(steps)}
                </div>
            ` : ''}

            ${recipe.description ? `
                <div class="detail-section">
                    <h3 class="detail-section-title">📝 小贴士</h3>
                    <p style="font-size:14px;color:var(--brown-light);line-height:1.8;">${processMarkdown(recipe.description)}</p>
                </div>
            ` : ''}

            <div class="detail-section">
                <h3 class="detail-section-title">📊 营养参考</h3>
                <div id="nutrition-bars" class="nutrition-bars">
                    <div style="text-align:center;padding:12px;font-size:12px;color:var(--gray-500);">加载中...</div>
                </div>
            </div>

            <div class="detail-actions">
                <button class="btn-outline" onclick="app.addIngredientsToShopping(${recipe.id})">🛒 加入采购单</button>
                <button class="btn-outline" onclick="app.sendFeedback(${recipe.id}, 'accept')">👍 喜欢</button>
                <button class="btn-outline" onclick="app.sendFeedback(${recipe.id}, 'reject')">👎 不喜欢</button>
            </div>
        `;

        $('#recipe-detail-content').innerHTML = detailHtml;

        // Load nutrition data
        loadNutrition(recipe.id);
    }

    async function loadNutrition(recipeId) {
        const container = $('#nutrition-bars');
        if (!container) return;
        try {
            const data = await apiGet(`/api/recipes/${recipeId}/nutrition`);
            const maxCalories = 800;
            const maxProtein = 50;
            const maxFat = 40;
            const maxCarbs = 100;
            const items = [
                { label: '热量', value: data.calories_kcal, unit: 'kcal', max: maxCalories, color: '#FF6B35' },
                { label: '蛋白质', value: data.protein_g, unit: 'g', max: maxProtein, color: '#4CAF50' },
                { label: '脂肪', value: data.fat_g, unit: 'g', max: maxFat, color: '#FF9800' },
                { label: '碳水', value: data.carbs_g, unit: 'g', max: maxCarbs, color: '#2196F3' },
            ];
            container.innerHTML = items.map(item => {
                const pct = Math.min(100, Math.round((item.value / item.max) * 100));
                return `
                    <div class="nutrition-bar-row">
                        <span class="nutrition-bar-label">${item.label}</span>
                        <div class="nutrition-bar-track">
                            <div class="nutrition-bar-fill" style="width:${pct}%;background:${item.color};"></div>
                        </div>
                        <span class="nutrition-bar-value">${item.value}${item.unit}</span>
                    </div>
                `;
            }).join('') + `<p style="font-size:10px;color:var(--gray-500);margin-top:6px;text-align:right;">${data.note}</p>`;
        } catch {
            container.innerHTML = '<p style="font-size:12px;color:var(--gray-500);text-align:center;">暂无营养数据</p>';
        }
    }

    // ---- Fridge-based Recommendation ----

    async function searchByIngredients() {
        const input = $('#fridge-input').value.trim();
        if (!input) {
            showToast('请输入至少一种食材', 'error');
            return;
        }

        // Parse ingredients (comma, Chinese comma, space separated)
        const ingredients = input.split(/[,，\s]+/).map(s => s.trim()).filter(Boolean);
        state.fridgeIngredients = ingredients;

        renderFridgeTags();
        const resultsContainer = $('#fridge-results');
        resultsContainer.innerHTML = '<div style="text-align:center;padding:24px;"><div class="spinner" style="margin:0 auto;"></div><p style="margin-top:8px;font-size:13px;color:var(--gray-500);">正在匹配菜谱...</p></div>';
        $('#fridge-empty').classList.add('hidden');

        try {
            const data = await apiPost('/api/recommend/fridge', { ingredients });
            const recipes = data.recipes || data.items || data || [];

            if (recipes.length === 0) {
                resultsContainer.innerHTML = '';
                $('#fridge-empty').classList.remove('hidden');
                $('#fridge-empty').querySelector('p').textContent = '没有找到匹配的菜谱';
            } else {
                resultsContainer.innerHTML = recipes.map(recipe => {
                    const emoji = getFoodEmoji(recipe.name);
                    const match = recipe.match_percent || recipe.matchPercent || recipe.match_score || 0;
                    const matchDisplay = Math.round(match);
                    const cookTime = recipe.cook_time || recipe.cookTime || '--';

                    return `
                        <div class="fridge-result-card" data-id="${recipe.id}">
                            <div class="fridge-result-icon">${emoji}</div>
                            <div class="fridge-result-info">
                                <div class="fridge-result-name">${escapeHtml(recipe.name)}</div>
                                <div class="fridge-result-meta">⏱ ${escapeHtml(String(cookTime))}</div>
                                <div class="match-bar"><div class="match-bar-fill" style="width:${matchDisplay}%"></div></div>
                            </div>
                            <div class="match-percent">${matchDisplay}%</div>
                        </div>
                    `;
                }).join('');
            }
        } catch (err) {
            resultsContainer.innerHTML = '';
            showToast('匹配失败，请重试', 'error');
        }
    }

    function renderFridgeTags() {
        const container = $('#fridge-tags');
        container.innerHTML = state.fridgeIngredients.map((ing, i) => `
            <span class="fridge-tag">${escapeHtml(ing)}<span class="remove-tag" data-index="${i}">&times;</span></span>
        `).join('');
    }

    function removeFridgeIngredient(index) {
        state.fridgeIngredients.splice(index, 1);
        renderFridgeTags();
        if (state.fridgeIngredients.length > 0) {
            searchByIngredients();
        } else {
            $('#fridge-results').innerHTML = '';
            $('#fridge-empty').classList.remove('hidden');
        }
    }

    // ---- Shopping List ----

    async function addIngredientsToShopping(recipeId) {
        try {
            showLoading();
            const data = await apiPost('/api/shopping/generate', { recipe_ids: [recipeId] });
            state.shoppingList = data;
            renderShoppingList(data);
            showToast('已添加到采购清单', 'success');
        } catch (err) {
            showToast('添加失败', 'error');
        } finally {
            hideLoading();
        }
    }

    function renderShoppingList(data) {
        const container = $('#shopping-list');
        const emptyEl = $('#shopping-empty');

        if (!data || !data.items || data.items.length === 0) {
            container.classList.add('hidden');
            emptyEl.classList.remove('hidden');
            return;
        }

        emptyEl.classList.add('hidden');
        container.classList.remove('hidden');

        // Group items by category
        const groups = {};
        (data.items || []).forEach(item => {
            const cat = item.category || item.type || '其他';
            if (!groups[cat]) groups[cat] = [];
            groups[cat].push(item);
        });

        const categoryEmojis = {
            '蔬菜': '🥬', '肉类': '🥩', '水产': '🐟', '海鲜': '🦐',
            '蛋奶': '🥚', '调料': '🧂', '干货': '🫘', '主食': '🍚',
            '水果': '🍎', '饮品': '🥤', '其他': '📦',
        };

        container.innerHTML = Object.entries(groups).map(([cat, items]) => {
            const catEmoji = categoryEmojis[cat] || '📦';
            return `
                <div class="shopping-category">
                    <div class="shopping-category-header">${catEmoji} ${escapeHtml(cat)}</div>
                    ${items.map((item, idx) => `
                        <div class="shopping-item ${item.bought ? 'bought' : ''}" data-list-id="${data.id || data.list_id}" data-item-id="${item.id || idx}">
                            <div class="shopping-checkbox ${item.bought ? 'checked' : ''}">${item.bought ? '✓' : ''}</div>
                            <span class="shopping-item-name">${escapeHtml(item.name || item.ingredient || '')}</span>
                            <span class="shopping-item-amount">${escapeHtml(String(item.amount || ''))}${escapeHtml(item.unit || '')}</span>
                        </div>
                    `).join('')}
                </div>
            `;
        }).join('');
    }

    async function toggleShoppingItem(listId, itemId, bought) {
        try {
            await apiPut(`/api/shopping/${listId}/items/${itemId}`, { bought });
        } catch (err) {
            showToast('更新失败', 'error');
        }
    }

    // ---- Weekly Plan ----

    async function loadWeeklyPlan() {
        const container = $('#weekly-plan');
        const emptyEl = $('#weekly-empty');

        if (state.weeklyPlan) {
            renderWeeklyPlan(state.weeklyPlan);
            return;
        }

        container.innerHTML = '<div style="text-align:center;padding:24px;"><div class="spinner" style="margin:0 auto;"></div></div>';

        try {
            const data = await apiGet('/api/recommend/weekly');
            state.weeklyPlan = data;
            renderWeeklyPlan(data);
        } catch (err) {
            container.innerHTML = '';
            emptyEl.classList.remove('hidden');
        }
    }

    const MEAL_LABELS = { breakfast: '早餐', lunch: '午餐', dinner: '晚餐' };

    function renderWeeklyPlan(data) {
        const container = $('#weekly-plan');
        const emptyEl = $('#weekly-empty');

        const days = data.weekly_plan || data.days || data.plan || data || [];
        if (!Array.isArray(days) || days.length === 0) {
            container.innerHTML = '';
            emptyEl.classList.remove('hidden');
            return;
        }

        emptyEl.classList.add('hidden');

        const dayNames = ['周一', '周二', '周三', '周四', '周五', '周六', '周日'];
        const today = new Date().getDay();
        const todayIdx = today === 0 ? 6 : today - 1;

        const daysHtml = days.map((day, i) => {
            const isToday = i === todayIdx;
            const meals = day.meals || {};

            let mealsHtml = '';
            if (typeof meals === 'object' && !Array.isArray(meals)) {
                mealsHtml = Object.entries(meals).map(([mealKey, mealData]) => {
                    const label = MEAL_LABELS[mealKey] || mealKey;
                    const name = typeof mealData === 'string' ? mealData : (mealData.name || '');
                    const recipeId = typeof mealData === 'object' ? mealData.id : null;
                    return `
                        <div class="weekly-meal-row">
                            <span class="weekly-meal-label">${escapeHtml(label)}</span>
                            <span class="weekly-meal-name" ${recipeId ? `data-id="${recipeId}"` : ''}>${escapeHtml(name)}</span>
                            <button class="btn-meal-replace" data-day="${i}" data-meal="${mealKey}" title="换一道">🔄</button>
                        </div>
                    `;
                }).join('');
            }

            return `
                <div class="weekly-day">
                    <div class="weekly-day-header ${isToday ? 'today' : ''}">
                        ${dayNames[i] || `第${i + 1}天`}
                        ${isToday ? ' (今天)' : ''}
                    </div>
                    <div class="weekly-meals">
                        ${mealsHtml || '<p style="padding:8px 0;font-size:13px;color:var(--gray-500);">暂无安排</p>'}
                    </div>
                </div>
            `;
        }).join('');

        container.innerHTML = daysHtml + `
            <div class="weekly-actions">
                <button class="btn-primary btn-full" id="btn-weekly-shopping">📋 生成本周采购清单</button>
            </div>
            <div id="weekly-nutrition" class="weekly-nutrition"></div>
        `;

        // Bind replace buttons
        container.querySelectorAll('.btn-meal-replace').forEach(btn => {
            btn.addEventListener('click', () => replaceWeeklyMeal(btn));
        });

        // Bind shopping list button
        const shopBtn = $('#btn-weekly-shopping');
        if (shopBtn) {
            shopBtn.addEventListener('click', generateWeeklyShopping);
        }

        // Load nutrition overview
        loadWeeklyNutrition(days);
    }

    async function replaceWeeklyMeal(btn) {
        const mealType = btn.dataset.meal;
        btn.disabled = true;
        btn.textContent = '⏳';
        try {
            const data = await apiPost(`/api/recommend/weekly/replace?meal_type=${mealType}`);
            if (data && data.recipe) {
                const row = btn.closest('.weekly-meal-row');
                const nameEl = row.querySelector('.weekly-meal-name');
                nameEl.textContent = data.recipe.name;
                nameEl.dataset.id = data.recipe.id;
                // Invalidate cached weekly plan
                state.weeklyPlan = null;
                showToast('已替换', 'success');
            }
        } catch {
            showToast('替换失败', 'error');
        } finally {
            btn.disabled = false;
            btn.textContent = '🔄';
        }
    }

    async function generateWeeklyShopping() {
        try {
            showToast('正在生成采购清单...', 'info');
            const data = await apiPost('/api/recommend/weekly/shopping');
            if (data) {
                state.shoppingList = data;
                switchSubTab('shopping');
                renderShoppingList(data);
                showToast('采购清单已生成', 'success');
            }
        } catch {
            showToast('生成失败', 'error');
        }
    }

    async function loadWeeklyNutrition(days) {
        const container = $('#weekly-nutrition');
        if (!container) return;

        // Collect all recipe IDs
        const recipeIds = [];
        days.forEach(day => {
            const meals = day.meals || {};
            Object.values(meals).forEach(m => {
                if (typeof m === 'object' && m.id) recipeIds.push(m.id);
            });
        });
        if (recipeIds.length === 0) return;

        // Fetch nutrition for each recipe (batch)
        let totalCal = 0, totalProtein = 0, totalFat = 0, totalCarbs = 0;
        let count = 0;
        await Promise.all(recipeIds.map(async (id) => {
            try {
                const n = await apiGet(`/api/recipes/${id}/nutrition`);
                totalCal += n.calories_kcal || 0;
                totalProtein += n.protein_g || 0;
                totalFat += n.fat_g || 0;
                totalCarbs += n.carbs_g || 0;
                count++;
            } catch {}
        }));

        if (count === 0) return;

        const avgCal = Math.round(totalCal / count);
        const avgProtein = Math.round(totalProtein / count);
        const avgFat = Math.round(totalFat / count);
        const avgCarbs = Math.round(totalCarbs / count);

        const bars = [
            { label: '热量', value: avgCal, unit: 'kcal', max: 800, color: '#FF6B35' },
            { label: '蛋白质', value: avgProtein, unit: 'g', max: 50, color: '#4CAF50' },
            { label: '脂肪', value: avgFat, unit: 'g', max: 40, color: '#FF9800' },
            { label: '碳水', value: avgCarbs, unit: 'g', max: 100, color: '#2196F3' },
        ];

        container.innerHTML = `
            <h3 class="section-mini-title">📊 本周营养概览（日均）</h3>
            ${bars.map(b => {
                const pct = Math.min(100, Math.round((b.value / b.max) * 100));
                return `
                    <div class="nutrition-bar-row">
                        <span class="nutrition-bar-label">${b.label}</span>
                        <div class="nutrition-bar-track">
                            <div class="nutrition-bar-fill" style="width:${pct}%;background:${b.color};"></div>
                        </div>
                        <span class="nutrition-bar-value">${b.value}${b.unit}</span>
                    </div>
                `;
            }).join('')}
        `;
    }

    // ---- Knowledge Base ----

    let knowledgeData = null;
    let currentKbCategory = '';

    async function loadKnowledge() {
        if (knowledgeData) {
            renderKnowledgeList(knowledgeData, currentKbCategory);
            return;
        }
        const listEl = $('#knowledge-list');
        const emptyEl = $('#knowledge-empty');
        listEl.innerHTML = '<div style="text-align:center;padding:24px;"><div class="spinner" style="margin:0 auto;"></div></div>';

        try {
            const data = await apiGet('/api/tips/list');
            knowledgeData = data;
            renderKnowledgeFilters(data.categories || []);
            renderKnowledgeList(data, currentKbCategory);
        } catch {
            listEl.innerHTML = '';
            emptyEl.classList.remove('hidden');
        }
    }

    function renderKnowledgeFilters(categories) {
        const container = $('#knowledge-filters');
        if (!container) return;
        const cats = categories.map(c => c.name);
        container.innerHTML = '<button class="filter-tag active" data-kb-cat="">全部</button>' +
            cats.map(c => `<button class="filter-tag" data-kb-cat="${escapeHtml(c)}">${escapeHtml(c)}</button>`).join('');
        container.querySelectorAll('.filter-tag').forEach(btn => {
            btn.addEventListener('click', () => {
                container.querySelectorAll('.filter-tag').forEach(b => b.classList.remove('active'));
                btn.classList.add('active');
                currentKbCategory = btn.dataset.kbCat;
                renderKnowledgeList(knowledgeData, currentKbCategory);
            });
        });
    }

    function renderKnowledgeList(data, filterCat) {
        const listEl = $('#knowledge-list');
        const emptyEl = $('#knowledge-empty');
        if (!listEl) return;

        const categories = data.categories || [];
        let articles = [];
        categories.forEach(cat => {
            if (!filterCat || cat.name === filterCat) {
                articles = articles.concat(cat.articles.map(a => ({ ...a })));
            }
        });

        if (articles.length === 0) {
            listEl.innerHTML = '';
            emptyEl.classList.remove('hidden');
            return;
        }
        emptyEl.classList.add('hidden');

        listEl.innerHTML = articles.map(a => `
            <div class="knowledge-card" data-tip="${escapeHtml(a.filename)}">
                <div class="knowledge-card-title">${escapeHtml(a.title)}</div>
                <div class="knowledge-card-meta">
                    <span class="knowledge-card-cat">${escapeHtml(a.category)}</span>
                </div>
                ${a.summary ? `<div class="knowledge-card-summary">${escapeHtml(a.summary)}</div>` : ''}
            </div>
        `).join('');

        listEl.querySelectorAll('.knowledge-card').forEach(card => {
            card.addEventListener('click', () => {
                const tipName = card.dataset.tip;
                showTipModal(tipName);
            });
        });
    }

    // ---- Preferences ----

    async function loadPreferences() {
        try {
            const data = await apiGet('/api/user/preferences');
            state.preferences = data;
            applyPreferences(data);
        } catch (err) {
            // Use defaults
        }
    }

    function applyPreferences(prefs) {
        if (!prefs) return;

        // Family count
        const count = prefs.family_count || prefs.familyCount || 3;
        $('#family-count').textContent = count;

        // Member types
        const memberTypes = prefs.member_types || prefs.memberTypes || [];
        $$('#member-types .select-tag').forEach(tag => {
            tag.classList.toggle('active', memberTypes.includes(tag.dataset.value));
        });

        // Taste prefs
        const tastes = prefs.taste_preferences || prefs.tastePreferences || [];
        $$('#taste-prefs .select-tag').forEach(tag => {
            tag.classList.toggle('active', tastes.includes(tag.dataset.value));
        });

        // Allergies
        const allergies = prefs.allergies || [];
        $$('#allergy-prefs .select-tag').forEach(tag => {
            tag.classList.toggle('active', allergies.includes(tag.dataset.value));
        });
    }

    async function savePreferences() {
        const familyCount = parseInt($('#family-count').textContent) || 3;
        const memberTypes = $$('#member-types .select-tag.active').map(t => t.dataset.value);
        const tastePreferences = $$('#taste-prefs .select-tag.active').map(t => t.dataset.value);
        const allergies = $$('#allergy-prefs .select-tag.active').map(t => t.dataset.value);

        const payload = {
            family_count: familyCount,
            member_types: memberTypes,
            taste_preferences: tastePreferences,
            allergies: allergies,
        };

        try {
            showLoading();
            await apiPut('/api/user/preferences', payload);
            state.preferences = payload;
            showToast('设置已保存', 'success');
        } catch (err) {
            showToast('保存失败，请重试', 'error');
        } finally {
            hideLoading();
        }
    }

    // ---- Feedback ----

    async function sendFeedback(recipeId, feedbackType) {
        try {
            await apiPost('/api/recommend/feedback', {
                recipe_id: recipeId,
                feedback_type: feedbackType,
            });
            showToast(feedbackType === 'accept' ? '已标记为喜欢' : '已标记为不喜欢', 'success');
        } catch (err) {
            showToast('反馈失败', 'error');
        }
    }

    // ---- Tip Modal ----

    async function showTipModal(tipName) {
        const modal = $('#tip-modal');
        const titleEl = $('#tip-modal-title');
        const bodyEl = $('#tip-modal-body');

        modal.classList.remove('hidden');
        titleEl.textContent = '加载中...';
        bodyEl.innerHTML = '<div style="text-align:center;padding:24px;"><div class="spinner" style="margin:0 auto;"></div></div>';

        try {
            const data = await apiGet(`/api/tips/${encodeURIComponent(tipName)}`);
            titleEl.textContent = data.title || tipName;
            bodyEl.innerHTML = simpleMarkdownToHtml(data.content);
        } catch (err) {
            titleEl.textContent = '加载失败';
            bodyEl.innerHTML = '<p style="text-align:center;color:var(--gray-500);">无法加载技巧内容</p>';
        }
    }

    function hideTipModal() {
        $('#tip-modal').classList.add('hidden');
    }

    function simpleMarkdownToHtml(md) {
        if (!md) return '';
        let html = escapeHtml(md);
        html = html.replace(/^### (.+)$/gm, '<h3>$1</h3>');
        html = html.replace(/^## (.+)$/gm, '<h2>$1</h2>');
        html = html.replace(/^# (.+)$/gm, '<h1>$1</h1>');
        html = html.replace(/\*\*([^*]+)\*\*/g, '<b>$1</b>');
        html = html.replace(/`([^`]+)`/g, '<code>$1</code>');
        html = html.replace(/^[\-\*]\s+(.+)$/gm, '<li>$1</li>');
        html = html.replace(/((?:<li>.*<\/li>\s*)+)/g, '<ul>$1</ul>');
        html = html.replace(/\n\n/g, '</p><p>');
        html = html.replace(/\n/g, '<br>');
        html = '<p>' + html + '</p>';
        html = html.replace(/<p>\s*<\/p>/g, '');
        return html;
    }

    // ---- Event Binding ----

    function bindEvents() {
        // Tab bar
        $$('.tab-item').forEach(btn => {
            btn.addEventListener('click', () => switchTab(btn.dataset.tab));
        });

        // Quick entry grid
        $$('.quick-item').forEach(item => {
            item.addEventListener('click', () => {
                const action = item.dataset.action;
                switch (action) {
                    case 'clear-fridge':
                        switchTab('assistant');
                        switchSubTab('clear-fridge');
                        break;
                    case 'shopping-list':
                        switchTab('assistant');
                        switchSubTab('shopping');
                        break;
                    case 'weekly-plan':
                        switchTab('assistant');
                        switchSubTab('weekly');
                        break;
                    case 'random-recipe':
                        showRandomModal();
                        break;
                }
            });
        });

        // Recipe card clicks (delegation)
        document.addEventListener('click', (e) => {
            const card = e.target.closest('.recipe-card');
            if (card && card.dataset.id) {
                showRecipeDetail(parseInt(card.dataset.id));
            }
        });

        // Fridge result card clicks
        document.addEventListener('click', (e) => {
            const card = e.target.closest('.fridge-result-card');
            if (card && card.dataset.id) {
                showRecipeDetail(parseInt(card.dataset.id));
            }
        });

        // Weekly plan recipe clicks
        document.addEventListener('click', (e) => {
            const mealName = e.target.closest('.weekly-meal-name');
            if (mealName && mealName.dataset.id) {
                showRecipeDetail(parseInt(mealName.dataset.id));
            }
        });

        // Tip link clicks
        document.addEventListener('click', (e) => {
            const tipLink = e.target.closest('.tip-link');
            if (tipLink) {
                showTipModal(tipLink.dataset.tip);
            }
        });

        // Tip modal close
        const tipCloseBtn = $('#tip-modal-close');
        if (tipCloseBtn) {
            tipCloseBtn.addEventListener('click', hideTipModal);
        }
        const tipOverlay = $('.tip-modal-overlay');
        if (tipOverlay) {
            tipOverlay.addEventListener('click', hideTipModal);
        }

        // Refresh buttons (换一批)
        $$('.btn-refresh').forEach(btn => {
            btn.addEventListener('click', () => {
                const meal = btn.dataset.meal;
                if (meal) loadSingleMeal(meal);
            });
        });

        // Random modal
        const randomCloseBtn = $('#random-close');
        if (randomCloseBtn) randomCloseBtn.addEventListener('click', hideRandomModal);
        const randomOverlay = $('#random-overlay');
        if (randomOverlay) randomOverlay.addEventListener('click', hideRandomModal);
        const btnFullRandom = $('#btn-full-random');
        if (btnFullRandom) btnFullRandom.addEventListener('click', doFullRandom);
        const btnPrefRandom = $('#btn-pref-random');
        if (btnPrefRandom) btnPrefRandom.addEventListener('click', doPrefRandom);

        // Random modal meal tags
        const randomMealTags = $('#random-meal-tags');
        if (randomMealTags) {
            randomMealTags.addEventListener('click', (e) => {
                const tag = e.target.closest('.filter-tag');
                if (!tag) return;
                $$('#random-meal-tags .filter-tag').forEach(t => t.classList.remove('active'));
                tag.classList.add('active');
            });
        }

        // Random modal taste tags
        const randomTasteTags = $('#random-taste-tags');
        if (randomTasteTags) {
            randomTasteTags.addEventListener('click', (e) => {
                const tag = e.target.closest('.select-tag');
                if (!tag) return;
                tag.classList.toggle('active');
            });
        }

        // Random modal count buttons
        document.addEventListener('click', (e) => {
            const btn = e.target.closest('.servings-btn');
            if (!btn || !btn.dataset.target) return;
            const targetId = btn.dataset.target;
            const numEl = $(`#${targetId}`);
            if (!numEl) return;
            let val = parseInt(numEl.textContent) || 2;
            val = Math.max(1, Math.min(10, val + parseInt(btn.dataset.n)));
            numEl.textContent = val;
        });

        // Back button from detail
        $('#recipe-back').addEventListener('click', () => {
            $('#page-recipe-detail').classList.remove('active');
            $$('.page').forEach(p => p.classList.remove('active'));
            $(`#page-${state.currentTab}`).classList.add('active');
        });

        // Recipe search
        $('#search-btn').addEventListener('click', () => {
            state.recipeKeyword = $('#recipe-search').value.trim();
            loadRecipes(true);
        });

        $('#recipe-search').addEventListener('keydown', (e) => {
            if (e.key === 'Enter') {
                state.recipeKeyword = $('#recipe-search').value.trim();
                loadRecipes(true);
            }
        });

        // Recipe filter tags
        $$('#recipe-filters .filter-tag').forEach(tag => {
            tag.addEventListener('click', () => {
                $$('#recipe-filters .filter-tag').forEach(t => t.classList.remove('active'));
                tag.classList.add('active');
                state.recipeCategory = tag.dataset.category;
                loadRecipes(true);
            });
        });

        // Time filter tags (Task 2)
        const timeFilters = $('#time-filters');
        if (timeFilters) {
            timeFilters.addEventListener('click', (e) => {
                const tag = e.target.closest('.filter-tag');
                if (!tag) return;
                $$('#time-filters .filter-tag').forEach(t => t.classList.remove('active'));
                tag.classList.add('active');
                state.timeCategory = tag.dataset.time || '';
                loadRecipes(true);
            });
        }

        // Servings selector buttons (Task 6)
        document.addEventListener('click', (e) => {
            const btn = e.target.closest('.servings-btn');
            if (!btn || !state.currentRecipe) return;
            const delta = parseInt(btn.dataset.n);
            const numEl = $('#servings-num');
            if (!numEl) return;
            let current = parseInt(numEl.textContent) || 2;
            current = Math.max(1, Math.min(20, current + delta));
            numEl.textContent = current;
            const container = $('#ingredients-container');
            if (container) {
                container.innerHTML = renderIngredients(
                    state.currentRecipe.ingredients, current, state.currentRecipe.default_servings || 2
                );
            }
        });

        // Load more
        $('#load-more-btn').addEventListener('click', () => {
            state.recipePage++;
            loadRecipes(false);
        });

        // Sub-tabs (Assistant)
        $$('.sub-tab').forEach(btn => {
            btn.addEventListener('click', () => switchSubTab(btn.dataset.subtab));
        });

        // Fridge search
        $('#fridge-search-btn').addEventListener('click', searchByIngredients);
        $('#fridge-input').addEventListener('keydown', (e) => {
            if (e.key === 'Enter') searchByIngredients();
        });

        // Fridge tag removal (delegation)
        $('#fridge-tags').addEventListener('click', (e) => {
            const removeBtn = e.target.closest('.remove-tag');
            if (removeBtn) {
                removeFridgeIngredient(parseInt(removeBtn.dataset.index));
            }
        });

        // Shopping list checkbox toggle (delegation)
        $('#shopping-list').addEventListener('click', (e) => {
            const item = e.target.closest('.shopping-item');
            if (!item) return;

            const checkbox = item.querySelector('.shopping-checkbox');
            const isBought = !checkbox.classList.contains('checked');
            const listId = item.dataset.listId;
            const itemId = item.dataset.itemId;

            checkbox.classList.toggle('checked');
            checkbox.textContent = isBought ? '✓' : '';
            item.classList.toggle('bought');

            if (listId && itemId) {
                toggleShoppingItem(listId, itemId, isBought);
            }
        });

        // Refresh weekly plan
        $('#refresh-weekly').addEventListener('click', () => {
            state.weeklyPlan = null;
            loadWeeklyPlan();
        });

        // Profile: stepper
        $$('.stepper-btn').forEach(btn => {
            btn.addEventListener('click', () => {
                const target = btn.dataset.target;
                const el = $(`#${target}`);
                let val = parseInt(el.textContent) || 1;
                if (btn.dataset.action === 'increase') {
                    val = Math.min(val + 1, 20);
                } else {
                    val = Math.max(val - 1, 1);
                }
                el.textContent = val;
            });
        });

        // Profile: multi-select tags
        $$('.multi-select .select-tag').forEach(tag => {
            tag.addEventListener('click', () => {
                tag.classList.toggle('active');
            });
        });

        // Save preferences
        $('#save-prefs').addEventListener('click', savePreferences);
    }

    // ---- Random Recipe Modal ----

    function showRandomModal() {
        $('#random-modal').classList.remove('hidden');
        $('#random-results').innerHTML = '';
    }

    function hideRandomModal() {
        $('#random-modal').classList.add('hidden');
    }

    async function doFullRandom() {
        const resultsEl = $('#random-results');
        resultsEl.innerHTML = '<div style="text-align:center;padding:24px;"><div class="spinner" style="margin:0 auto;"></div></div>';
        try {
            const recipes = [];
            for (let i = 0; i < 3; i++) {
                const data = await apiGet('/api/recipes/random');
                const r = Array.isArray(data) ? data[0] : data;
                if (r && r.id) recipes.push(r);
            }
            if (recipes.length > 0) {
                resultsEl.innerHTML = '<h4 style="margin-bottom:12px;color:var(--brown);">为你随机挑选：</h4>' +
                    recipes.map(r => renderRecipeCard(r)).join('');
            } else {
                resultsEl.innerHTML = '<p style="text-align:center;color:var(--gray-500);">没有找到菜谱</p>';
            }
        } catch (err) {
            resultsEl.innerHTML = '<p style="text-align:center;color:var(--gray-500);">推荐失败</p>';
        }
    }

    async function doPrefRandom() {
        const resultsEl = $('#random-results');
        const mealTag = $$('#random-meal-tags .filter-tag.active')[0];
        const mealType = mealTag ? mealTag.dataset.meal : '';
        const tastes = $$('#random-taste-tags .select-tag.active').map(t => t.dataset.value);

        resultsEl.innerHTML = '<div style="text-align:center;padding:24px;"><div class="spinner" style="margin:0 auto;"></div></div>';

        try {
            let url = '/api/recommend/daily?count=3';
            if (mealType) url += `&meal_type=${mealType}`;
            const data = await apiGet(url);
            const recipes = Array.isArray(data) ? data : (data.recipes || data.items || []);
            if (recipes.length > 0) {
                resultsEl.innerHTML = '<h4 style="margin-bottom:12px;color:var(--brown);">为你推荐：</h4>' +
                    recipes.map(r => renderRecipeCard(r)).join('');
            } else {
                resultsEl.innerHTML = '<p style="text-align:center;color:var(--gray-500);">暂无匹配推荐</p>';
            }
        } catch (err) {
            resultsEl.innerHTML = '<p style="text-align:center;color:var(--gray-500);">推荐失败</p>';
        }
    }

    // ---- Time Feedback ----

    function showTimeFeedback(recipeId) {
        const current = state.currentRecipe ? state.currentRecipe.cook_time_min : 0;
        const options = [10, 15, 20, 30, 45, 60, 90, 120].map(t =>
            `<option value="${t}" ${t === current ? 'selected' : ''}>${t} 分钟</option>`
        ).join('');
        const html = `
            <div class="time-feedback-form">
                <label>预估实际烹饪时间：</label>
                <select id="time-feedback-select">${options}</select>
                <button class="btn-primary" onclick="app.submitTimeFeedback(${recipeId})">提交反馈</button>
            </div>
        `;
        const container = $('#time-feedback-area');
        if (container) container.innerHTML = html;
    }

    async function submitTimeFeedback(recipeId) {
        const select = $('#time-feedback-select');
        if (!select) return;
        const time = parseInt(select.value);
        try {
            await apiPost(`/api/recipes/${recipeId}/time-feedback?suggested_time=${time}`);
            showToast('感谢反馈！', 'success');
            const container = $('#time-feedback-area');
            if (container) container.innerHTML = '<span style="color:var(--success);font-size:12px;">✓ 已反馈</span>';
        } catch (err) {
            showToast('反馈失败', 'error');
        }
    }

    // ---- Initialize ----

    function init() {
        bindEvents();
        switchTab('home');

        // Handle hash routing
        window.addEventListener('hashchange', () => {
            const hash = location.hash.slice(1);
            if (['home', 'recipes', 'assistant', 'profile'].includes(hash)) {
                switchTab(hash);
            }
        });

        const hash = location.hash.slice(1);
        if (hash && ['home', 'recipes', 'assistant', 'profile'].includes(hash)) {
            switchTab(hash);
        }
    }

    // Expose methods needed by inline handlers
    window.app = {
        addIngredientsToShopping,
        sendFeedback,
        showTimeFeedback,
        submitTimeFeedback,
    };

    // Start
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', init);
    } else {
        init();
    }

})();
