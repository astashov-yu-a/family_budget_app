# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project

Django + SQLite family budget tracker (local, single-user, no auth). Server-rendered templates styled with Bootstrap 5, dynamic interactions via HTMX, charts via Chart.js — no SPA/JS framework. Full spec is in `TS_family_budget.md` (Russian).

## Commands

```bash
# Setup
python -m venv venv
venv\Scripts\activate          # Windows
pip install -r requirements.txt

# Run
python manage.py migrate       # also runs the seed-data migrations (catalog/migrations/0002_seed_data.py, 0004_seed_personal_expense_types.py)
python manage.py runserver

# Tests
pytest                         # all tests
pytest catalog/tests.py -q     # one app
pytest records/tests.py::RecordSaveViewTests::test_edit_purchase_replaces_items  # single test

# Migrations after model changes
python manage.py makemigrations <app>
```

There is no separate build/lint step configured; `pytest.ini` sets `DJANGO_SETTINGS_MODULE=config.settings`.

`start_server.bat` is a Windows double-click launcher for end users (activates venv, runs `migrate`, starts `runserver` in its own console window, opens the browser) — `create_desktop_shortcut.ps1` creates a Desktop `.lnk` pointing to it. Both are for the packaged/daily-use path, not development; keep using the commands above while working on the code.

## Architecture

Three Django apps, each owning its own `urls.py` included at the root in `config/urls.py` (no path prefix per app — each app's URL patterns are simply distinct strings, not namespaced by include-prefix):

- **`catalog`** — reference data models (`Category`, `Subcategory`, `Tag`, `Place`, `TransportType`, `PersonalExpenseType`, `Product`) plus the `/settings/` CRUD UI and product autocomplete (`/products/search/`).
- **`records`** — the transactional models (`Purchase`/`PurchaseItem`, `Transport`, `PersonalExpense`, `Restaurant`, `Cinema`, `Income`), the main record list (`/`), and the add/edit modal flow.
- **`reports`** — read-only aggregation views/services over `catalog`+`records` data, Chart.js report page, and CSV/Excel export.

All FKs from `records`/`reports` into `catalog` reference models use `on_delete=PROTECT`. This is load-bearing: `catalog.views.is_used()` detects whether a reference value can be deleted by generically walking `obj._meta.related_objects` and checking `.exists()` on each reverse accessor — it never hardcodes which models reference which. Adding a new FK to a catalog model automatically gets delete-protection in the Settings UI for free; no need to update `is_used()`.

### Unified record list

There is no shared "Entry" table. `records/services.py` (`get_unified_entries`, `get_single_entry_row`) queries each of the 6 record models separately, converts rows to a common `EntryRow` dataclass, and merges/sorts them in Python by `(date, created_at)`. This is intentional given the small expected data volume (personal budget app) — don't reach for a polymorphic model or DB-level UNION unless data volume actually becomes a problem. Adding a new "simple" record type (one with `date`/`amount`/`comment` like `Transport`/`PersonalExpense`/`Restaurant`/`Cinema`/`Income`) means: a model, a `ModelForm`, and one entry each in `records/views.py`'s `FORM_CLASSES`/`SIMPLE_MODELS`/`FIELDS_TEMPLATES` and `records/services.py`'s `ENTRY_TYPES`/`ENTRY_TYPE_LABELS`/`_SIMPLE_MODEL_MAP` — the list/filter/modal templates are all generic over these dicts and need no changes. The few spots that are *not* generic and must be updated by hand for a new expense-like type: `get_current_month_balance()` and `reports/services.py`'s `monthly_expenses`/`monthly_balance`/`entry_type_breakdown`/`flat_export_rows`, which each hardcode a tuple/dict of expense models.

The category filter on the main list only matches `Purchase` (via `items__product__category`) — the other five record types have no category, so they're excluded whenever a category filter is active. This is a deliberate product decision, not a bug.

### HTMX conventions used throughout

- Add/edit uses one Bootstrap modal (`#record-modal` in `templates/base.html`) whose body is swapped via HTMX. `records/views.record_add` → type selector → `record_add_fields` (loads type-specific fields into `#type-fields`) → `record_save` (single endpoint handles both create and update, keyed on a hidden `pk` field).
- Successful saves/deletes return an otherwise-empty response with the `HX-Trigger: recordSaved` header. `templates/records/list.html`'s `#entries-list` listens with `hx-trigger="recordSaved from:body"` and re-fetches itself (including `#filter-form` values via `hx-include`) — this is how the list and the current-month balance widget stay in sync after any mutation, without the mutating view needing to know about the list's current filter state.
- `static/js/app.js`'s listener for the `recordSaved` event is bound to `document`, not `document.body` — the library `<script>` tags in `base.html` are loaded synchronously in `<head>` (deliberately not `defer`, see below), so `document.body` doesn't exist yet when `app.js` first runs.
- Settings CRUD (`catalog/views.py`) is one generic set of views (`settings_tab`/`settings_add`/`settings_edit`/`settings_delete`) driven by the `REGISTRY` dict mapping a URL slug to `{model, form, label}`. Adding a 7th reference type means adding one `REGISTRY` entry + a `ModelForm`, not new views.
- Purchase items are submitted as parallel same-named array fields (`item_product`, `item_quantity`, `item_price`, `item_category`, `item_subcategory`, …) rather than a Django formset with per-row indices — this is what lets the HTMX "add item row" button just append another block of identically-named inputs with no server-side index bookkeeping. Parsed via `request.POST.getlist(...)` and zipped by position in `records/views._save_purchase`. A brand-new product's category/subcategory can themselves be quick-added inline (`item_category`/`item_subcategory` = `__new__` + `item_new_category_name`/`item_new_subcategory_name`), resolved by `_resolve_item_category`/`_resolve_item_subcategory`.
- Any "simple" record form with a `type` FK (currently `Transport`, `PersonalExpense`) supports quick-adding a brand-new type inline: the select gets a synthetic `+ Новый тип…` (`value="__new__"`) option appended client-side (`fields_simple.html`'s inline script), and `records/views.py`'s `TYPE_QUICK_ADD_MODELS` dict maps `entry_type → catalog model` so `_save_simple` can `get_or_create` the typed value from the parallel `new_type_name` field before validating the form. This mirrors the place quick-add on the purchase form (`place=__new__` + `new_place_name`).
- Chart.js data is embedded per-page via Django's `|json_script` filter and read from `<script type="application/json">` tags in `static/js/reports.js`; period-preset changes go through HTMX server round-trips, but category checkbox toggling and subcategory drill-down on the pie chart are pure client-side re-filtering of the already-loaded JSON (no extra requests).

### Known gotchas (don't "fix" without re-reading why)

- `records.models.Purchase.total_amount` and `reports/services.py`'s `_sum()` explicitly `.quantize(Decimal('0.01'))` the result of `Sum()` aggregates. SQLite computes `SUM()` in floating point internally regardless of column affinity, so raw aggregates can come back as `Decimal('99.9000000000000')` — the quantize call is required, not decorative.
- `catalog/views.product_search` and `records/views._find_by_name_casefold` deliberately filter in Python using `str.casefold()` instead of `.filter(name__icontains=...)`/`.filter(name__iexact=...)`. SQLite's `LIKE`-based case-insensitivity only folds ASCII, so `icontains`/`iexact` silently fail to match Cyrillic text differing only in case. This only scales because catalog data (products/tags) is small for a personal app.
- Chart.js bar charts must set `scales.y.beginAtZero: true` explicitly (see `static/js/reports.js`) — without it, Chart.js auto-scales the axis to the data range, which visually distorts single-bar/short-range charts.
- `Place.is_online` is intentionally never exposed in the record-add flow's place selector — it's a settings-only field used purely for the online/offline report split.
- `Decimal` quantities/prices must never be trimmed with `|floatformat:"-N"` — Django's `floatformat` only drops decimals when the value is a *whole* number (`1.000` → `1`), it does not strip trailing zeros within a genuine fraction (`0.500` stays `0,500`). Use the `trim_zeros` filter (`records/templatetags/records_extras.py`) instead, which normalizes the `Decimal` itself (and guards against `Decimal.normalize()`'s scientific-notation output for multiples of ten, e.g. `10.000` → `1E+1`).
- `TransportType.default_price` is surfaced to the add/edit form via a custom `TransportTypeSelect` widget (`records/forms.py`) that stamps `data-default-price` onto each `<option>` from `ModelChoiceIteratorValue.instance` (no extra query) — `static/js/app.js`'s `recalcTransportAmount()` reads it on `type`/`quantity` change to compute `amount`. It only ever *fills* `amount`; it never validates against it, so a manually edited `amount` is left alone until `type` or `quantity` changes again.
