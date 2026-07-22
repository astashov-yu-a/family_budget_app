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

function toggleTransportTypeQuickAdd(select) {
    const wrap = document.getElementById('new-transport-type-wrap');
    if (wrap) wrap.classList.toggle('d-none', select.value !== '__new__');
}

document.addEventListener('recordSaved', () => {
    const modalEl = document.getElementById('record-modal');
    const modal = bootstrap.Modal.getOrCreateInstance(modalEl);
    modal.hide();
});
