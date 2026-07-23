function selectProduct(el) {
    const row = el.closest('.item-row');
    if (!row) return;
    row.querySelector('[name="item_product"]').value = el.dataset.name;
    row.querySelector('.item-product-id').value = el.dataset.id;
    const categoryField = row.querySelector('[name="item_category"]');
    if (categoryField && el.dataset.category) categoryField.value = el.dataset.category;
    const subcategoryField = row.querySelector('[name="item_subcategory"]');
    if (subcategoryField) subcategoryField.value = el.dataset.subcategory || '';
    const tagsField = row.querySelector('[name="item_tags_text"]');
    if (tagsField) tagsField.value = el.dataset.tags || '';
    el.closest('.product-suggestions').innerHTML = '';
}

function filterSubcategoryOptions(subcategorySelect) {
    if (!subcategorySelect) return;
    const row = subcategorySelect.closest('.item-row');
    const categorySelect = row ? row.querySelector('.item-category') : null;
    const categoryId = categorySelect ? categorySelect.value : '';
    const restrict = categoryId && categoryId !== '__new__';
    let selectedStillVisible = false;
    subcategorySelect.querySelectorAll('option').forEach((opt) => {
        if (!opt.dataset.categoryId) return; // "—"/"+ Новая…" options always visible
        const visible = !restrict || opt.dataset.categoryId === categoryId;
        opt.hidden = !visible;
        if (visible && opt.selected) selectedStillVisible = true;
    });
    if (!selectedStillVisible) subcategorySelect.value = '';
}

function toggleNewCategoryInput(row) {
    const categorySelect = row.querySelector('.item-category');
    const input = row.querySelector('.item-new-category');
    if (input) input.classList.toggle('d-none', !categorySelect || categorySelect.value !== '__new__');
}

function toggleNewSubcategoryInput(row) {
    const subcategorySelect = row.querySelector('.item-subcategory');
    const input = row.querySelector('.item-new-subcategory');
    if (input) input.classList.toggle('d-none', !subcategorySelect || subcategorySelect.value !== '__new__');
}

function onItemCategoryChange(categorySelect) {
    const row = categorySelect.closest('.item-row');
    if (!row) return;
    filterSubcategoryOptions(row.querySelector('.item-subcategory'));
    toggleNewCategoryInput(row);
}

function onItemSubcategoryChange(subcategorySelect) {
    const row = subcategorySelect.closest('.item-row');
    if (!row) return;
    const categorySelect = row.querySelector('.item-category');
    const selectedOption = subcategorySelect.selectedOptions[0];
    if (categorySelect && selectedOption && selectedOption.dataset.categoryId) {
        categorySelect.value = selectedOption.dataset.categoryId;
        toggleNewCategoryInput(row);
    }
    filterSubcategoryOptions(subcategorySelect);
    toggleNewSubcategoryInput(row);
}

function removeItemRow(btn) {
    const container = document.getElementById('items-container');
    if (!container) return;
    if (container.querySelectorAll('.item-row').length > 1) {
        btn.closest('.item-row').remove();
        recalcPurchaseTotal();
    } else {
        alert('В покупке должна остаться хотя бы одна позиция.');
    }
}

function recalcPurchaseTotal() {
    let total = 0;
    document.querySelectorAll('.item-row .item-price').forEach((input) => {
        total += parseFloat(input.value) || 0;
    });
    const el = document.getElementById('purchase-total-preview');
    if (el) el.textContent = total.toFixed(2);
}

document.addEventListener('input', (e) => {
    if (e.target.classList.contains('item-price')) recalcPurchaseTotal();
});

function togglePlaceQuickAdd(select) {
    const wrap = document.getElementById('new-place-wrap');
    if (wrap) wrap.classList.toggle('d-none', select.value !== '__new__');
}

function recalcTransportAmount() {
    const typeSelect = document.querySelector('select[name="type"]');
    const quantityInput = document.querySelector('input[name="quantity"]');
    const amountInput = document.querySelector('input[name="amount"]');
    if (!typeSelect || !quantityInput || !amountInput) return;
    const selected = typeSelect.selectedOptions[0];
    const defaultPrice = selected ? selected.dataset.defaultPrice : '';
    if (!defaultPrice) return;
    const quantity = parseFloat(quantityInput.value) || 0;
    amountInput.value = (parseFloat(defaultPrice) * quantity).toFixed(2);
}

function toggleTypeQuickAdd(select) {
    const wrap = document.getElementById('new-type-wrap');
    if (wrap) wrap.classList.toggle('d-none', select.value !== '__new__');
}

document.addEventListener('recordSaved', () => {
    const modalEl = document.getElementById('record-modal');
    const modal = bootstrap.Modal.getOrCreateInstance(modalEl);
    modal.hide();
});
