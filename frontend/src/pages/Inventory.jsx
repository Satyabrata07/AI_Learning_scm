import API_BASE_URL from '../config';
import { useCallback, useEffect, useState } from 'react';

const API_URL = 'http://127.0.0.1:8000/inventory';
const PAGE_SIZE = 15;

const numberFormat = new Intl.NumberFormat('en-IN');

function formatDate(value) {
  if (!value) return '—';

  const date = new Date(value);

  if (Number.isNaN(date.getTime())) return value;

  return date.toLocaleDateString('en-IN', {
    day: '2-digit',
    month: 'short',
    year: 'numeric',
  });
}

function StockBadge({ status }) {
  const normalized = String(status || 'Unknown').toLowerCase();

  let className = 'ship-status-default';

  if (normalized === 'in stock') {
    className = 'ship-status-delivered';
  } else if (normalized === 'low stock') {
    className = 'ship-status-pending';
  } else if (normalized === 'out of stock') {
    className = 'ship-status-cancelled';
  } else if (normalized === 'overstock') {
    className = 'ship-status-transit';
  } else if (normalized === 'reorder required') {
    className = 'ship-status-pending';
  }

  return (
    <span className={`ship-status ${className}`}>
      {status || 'Unknown'}
    </span>
  );
}

function MetricCard({ label, value, note, icon, tone }) {
  return (
    <article className="ship-metric">
      <div className={`ship-metric-icon ${tone}`}>{icon}</div>
      <p>{label}</p>
      <h2>{numberFormat.format(Number(value || 0))}</h2>
      <span>{note}</span>
    </article>
  );
}

function InventoryDetails({ inventory, onClose }) {
  if (!inventory) return null;

  const details = [
    ['Inventory ID', inventory.inventory_id],
    ['Product ID', inventory.product_id],
    ['Product Name', inventory.product_name],
    ['Warehouse', inventory.warehouse],
    ['Available Quantity', numberFormat.format(inventory.available_quantity)],
    ['Reserved Quantity', numberFormat.format(inventory.reserved_quantity)],
    ['Reorder Level', numberFormat.format(inventory.reorder_level)],
    ['Total Stock Position', numberFormat.format(inventory.stock_position)],
    ['Stock Status', inventory.stock_status],
    [
      'At or Below Reorder Level',
      inventory.at_or_below_reorder_level ? 'Yes' : 'No'
    ],
    ['Last Updated', formatDate(inventory.last_updated)],
  ];

  return (
    <div className="ship-modal-backdrop" onMouseDown={onClose}>
      <section
        className="ship-modal"
        role="dialog"
        aria-modal="true"
        aria-labelledby="inventory-detail-title"
        onMouseDown={(event) => event.stopPropagation()}
      >
        <div className="ship-modal-heading">
          <div>
            <span className="ship-eyebrow">INVENTORY RECORD</span>
            <h2 id="inventory-detail-title">Inventory Details</h2>
            <p>{inventory.inventory_id}</p>
          </div>

          <button
            type="button"
            className="ship-close-button"
            onClick={onClose}
          >
            ×
          </button>
        </div>

        <div className="ship-detail-status">
          <StockBadge status={inventory.stock_status} />

          {inventory.at_or_below_reorder_level && (
            <span className="ship-delay-badge">
              Reorder Attention
            </span>
          )}
        </div>

        <div className="ship-detail-grid">
          {details.map(([label, value]) => (
            <div className="ship-detail-item" key={label}>
              <span>{label}</span>
              <strong>{value ?? '—'}</strong>
            </div>
          ))}
        </div>

        <div className="ship-modal-footer">
          <button
            type="button"
            className="ship-secondary-button"
            onClick={onClose}
          >
            Close
          </button>
        </div>
      </section>
    </div>
  );
}

function Inventory() {
  const [inventory, setInventory] = useState([]);
  const [stats, setStats] = useState(null);
  const [total, setTotal] = useState(0);

  const [searchInput, setSearchInput] = useState('');
  const [search, setSearch] = useState('');
  const [status, setStatus] = useState('');
  const [warehouse, setWarehouse] = useState('');
  const [reorderOnly, setReorderOnly] = useState(false);

  const [page, setPage] = useState(0);
  const [selectedInventory, setSelectedInventory] = useState(null);

  const [loading, setLoading] = useState(true);
  const [detailLoading, setDetailLoading] = useState(false);
  const [error, setError] = useState('');

  const loadStats = useCallback(async () => {
    const response = await fetch(`${API_URL}/stats`);

    if (!response.ok) {
      throw new Error('Unable to load inventory statistics.');
    }

    const result = await response.json();
    setStats(result);
  }, []);

  const loadInventory = useCallback(async () => {
    try {
      setLoading(true);
      setError('');

      const params = new URLSearchParams({
        skip: String(page * PAGE_SIZE),
        limit: String(PAGE_SIZE),
      });

      if (search) params.set('search', search);
      if (status) params.set('status', status);
      if (warehouse) params.set('warehouse', warehouse);
      if (reorderOnly) params.set('reorder_only', 'true');

      const response = await fetch(
        `${API_URL}?${params.toString()}`
      );

      if (!response.ok) {
        throw new Error('Unable to load inventory records.');
      }

      const result = await response.json();

      setInventory(result.inventory || []);
      setTotal(Number(result.total || 0));

    } catch (err) {
      setError(err.message || 'Unable to connect to inventory API.');
    } finally {
      setLoading(false);
    }
  }, [page, search, status, warehouse, reorderOnly]);

  useEffect(() => {
    loadStats().catch((err) => {
      setError(err.message || 'Unable to load inventory statistics.');
    });
  }, [loadStats]);

  useEffect(() => {
    loadInventory();
  }, [loadInventory]);

  const applySearch = (event) => {
    event.preventDefault();
    setPage(0);
    setSearch(searchInput.trim());
  };

  const resetFilters = () => {
    setSearchInput('');
    setSearch('');
    setStatus('');
    setWarehouse('');
    setReorderOnly(false);
    setPage(0);
  };

  const openDetails = async (inventoryId) => {
    try {
      setDetailLoading(true);

      const response = await fetch(
        `${API_URL}/${encodeURIComponent(inventoryId)}`
      );

      if (!response.ok) {
        throw new Error('Unable to load inventory details.');
      }

      const result = await response.json();
      setSelectedInventory(result);

    } catch (err) {
      setError(err.message || 'Unable to load inventory details.');
    } finally {
      setDetailLoading(false);
    }
  };

  const totalPages = Math.max(1, Math.ceil(total / PAGE_SIZE));

  const hasFilters = Boolean(
    search || status || warehouse || reorderOnly
  );

  return (
    <section className="dashboard-content ship-page">

      {/* PAGE HEADER */}
      <div className="page-heading ship-heading">
        <div>
          <div className="ship-eyebrow">WAREHOUSE MANAGEMENT</div>
          <h1>Inventory Management</h1>
          <p>
            Monitor stock levels, warehouse quantities and replenishment requirements.
          </p>
        </div>

        <div className="ship-live-indicator">
          <span />
          Live database data
        </div>
      </div>

      {stats && (
        <>
          {/* INVENTORY OVERVIEW */}
          <div className="ship-section-title">
            <div>
              <h2>Inventory overview</h2>
              <p>Current stock position across all warehouses.</p>
            </div>

            <span className="ship-snapshot-tag">
              LIVE STATISTICS
            </span>
          </div>

          <div className="ship-metrics-grid">
            <MetricCard
              label="Inventory records"
              value={stats.total_inventory_records}
              note="Total inventory entries"
              icon="▣"
              tone="blue"
            />

            <MetricCard
              label="Available quantity"
              value={stats.total_available_quantity}
              note="Current available stock"
              icon="✓"
              tone="green"
            />

            <MetricCard
              label="Reserved quantity"
              value={stats.total_reserved_quantity}
              note="Stock reserved for use"
              icon="◷"
              tone="violet"
            />

            <MetricCard
              label="Reorder attention"
              value={stats.at_or_below_reorder_level}
              note="At or below reorder level"
              icon="!"
              tone="amber"
            />
          </div>

          {/* STOCK STATUS DISTRIBUTION */}
          <section className="ship-status-panel">
            <div className="ship-section-title">
              <div>
                <h2>Stock status distribution</h2>
                <p>
                  Inventory records grouped by their current stock status.
                </p>
              </div>
            </div>

            <div className="ship-status-list">
              {Object.entries(stats.status_distribution || {}).map(
                ([label, count]) => {
                  const percentage = stats.total_inventory_records
                    ? (count / stats.total_inventory_records) * 100
                    : 0;

                  return (
                    <div className="ship-status-row" key={label}>
                      <div className="ship-status-row-heading">
                        <span>{label}</span>
                        <strong>
                          {numberFormat.format(count)} ({percentage.toFixed(1)}%)
                        </strong>
                      </div>

                      <div className="ship-status-track">
                        <div
                          className="ship-status-fill"
                          style={{ width: `${percentage}%` }}
                        />
                      </div>
                    </div>
                  );
                }
              )}
            </div>
          </section>

          {/* WAREHOUSE DISTRIBUTION */}
          <section className="ship-status-panel">
            <div className="ship-section-title">
              <div>
                <h2>Warehouse distribution</h2>
                <p>Inventory records available at each warehouse.</p>
              </div>
            </div>

            <div className="ship-status-list">
              {Object.entries(stats.warehouse_distribution || {}).map(
                ([label, count]) => {
                  const percentage = stats.total_inventory_records
                    ? (count / stats.total_inventory_records) * 100
                    : 0;

                  return (
                    <div className="ship-status-row" key={label}>
                      <div className="ship-status-row-heading">
                        <span>{label}</span>
                        <strong>
                          {numberFormat.format(count)} ({percentage.toFixed(1)}%)
                        </strong>
                      </div>

                      <div className="ship-status-track">
                        <div
                          className="ship-status-fill"
                          style={{ width: `${percentage}%` }}
                        />
                      </div>
                    </div>
                  );
                }
              )}
            </div>
          </section>

          <p className="ship-performance-note">
            Reorder attention is calculated using available quantity
            less than or equal to reorder level. It is separate from
            the source dataset's Reorder Required stock status.
          </p>
        </>
      )}

      {/* INVENTORY REGISTER */}
      <section className="ship-table-panel">
        <div className="ship-table-heading">
          <div>
            <h2>Inventory register</h2>
            <p>
              {numberFormat.format(total)} matching inventory records
            </p>
          </div>

          <span className="ship-snapshot-tag">
            INVENTORY REGISTER
          </span>
        </div>

        {/* FILTERS */}
        <form className="ship-filters" onSubmit={applySearch}>

          <label className="ship-search-field">
            Search inventory
            <div className="ship-search-input">
              <span>⌕</span>
              <input
                type="search"
                placeholder="Inventory ID, product, warehouse..."
                value={searchInput}
                onChange={(event) => setSearchInput(event.target.value)}
              />
            </div>
          </label>

          <label>
            Stock status
            <select
              value={status}
              onChange={(event) => {
                setStatus(event.target.value);
                setPage(0);
              }}
            >
              <option value="">All statuses</option>
              {Object.keys(stats?.status_distribution || {}).map((item) => (
                <option value={item} key={item}>
                  {item}
                </option>
              ))}
            </select>
          </label>

          <label>
            Warehouse
            <select
              value={warehouse}
              onChange={(event) => {
                setWarehouse(event.target.value);
                setPage(0);
              }}
            >
              <option value="">All warehouses</option>
              {Object.keys(stats?.warehouse_distribution || {}).map((item) => (
                <option value={item} key={item}>
                  {item}
                </option>
              ))}
            </select>
          </label>

          <button type="submit" className="ship-primary-button">
            Search
          </button>

          <button
            type="button"
            className={`ship-toggle-button ${reorderOnly ? 'selected' : ''}`}
            aria-pressed={reorderOnly}
            onClick={() => {
              setReorderOnly((current) => !current);
              setPage(0);
            }}
          >
            ⚠ Reorder attention
          </button>

          {hasFilters && (
            <button
              type="button"
              className="ship-clear-button"
              onClick={resetFilters}
            >
              Clear filters
            </button>
          )}
        </form>

        {/* ERROR MESSAGE */}
        {error && (
          <div className="ship-error">
            <strong>Unable to load inventory data</strong>
            <span>{error}</span>

            <button
              type="button"
              onClick={() => {
                loadStats().catch(() => {});
                loadInventory();
              }}
            >
              Retry
            </button>
          </div>
        )}

        {/* INVENTORY TABLE */}
        <div className="ship-table-wrap">
          <table className="ship-table">
            <thead>
              <tr>
                <th>Inventory ID</th>
                <th>Product</th>
                <th>Warehouse</th>
                <th>Available</th>
                <th>Reserved</th>
                <th>Reorder Level</th>
                <th>Stock Status</th>
                <th>Action</th>
              </tr>
            </thead>

            <tbody>
              {loading ? (
                <tr>
                  <td colSpan="8" className="ship-empty-cell">
                    Loading inventory records...
                  </td>
                </tr>
              ) : inventory.length === 0 ? (
                <tr>
                  <td colSpan="8" className="ship-empty-cell">
                    No inventory records found.
                  </td>
                </tr>
              ) : (
                inventory.map((item) => (
                  <tr key={item.inventory_id}>
                    <td>
                      <strong className="ship-id">
                        {item.inventory_id}
                      </strong>
                    </td>

                    <td>
                      <span className="ship-supplier">
                        {item.product_name || 'Unknown'}
                      </span>
                    </td>

                    <td>{item.warehouse || '—'}</td>

                    <td>
                      <strong>
                        {numberFormat.format(item.available_quantity)}
                      </strong>
                    </td>

                    <td>
                      {numberFormat.format(item.reserved_quantity)}
                    </td>

                    <td>
                      {numberFormat.format(item.reorder_level)}
                    </td>

                    <td>
                      <StockBadge status={item.stock_status} />
                    </td>

                    <td>
                      <button
                        type="button"
                        className="ship-view-button"
                        onClick={() => openDetails(item.inventory_id)}
                      >
                        View
                      </button>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>

        {/* PAGINATION */}
        <div className="ship-pagination">
          <span>
            Showing {total === 0 ? 0 : page * PAGE_SIZE + 1}
            {' – '}
            {Math.min((page + 1) * PAGE_SIZE, total)}
            {' of '}
            {numberFormat.format(total)}
          </span>

          <div>
            <button
              type="button"
              disabled={page === 0 || loading}
              onClick={() => setPage((current) => Math.max(0, current - 1))}
            >
              Previous
            </button>

            <span>
              Page {page + 1} of {totalPages}
            </span>

            <button
              type="button"
              disabled={page >= totalPages - 1 || loading}
              onClick={() => setPage((current) => current + 1)}
            >
              Next
            </button>
          </div>
        </div>
      </section>

      {detailLoading && (
        <div className="ship-detail-loading">
          Loading inventory details...
        </div>
      )}

      {selectedInventory && (
        <InventoryDetails
          inventory={selectedInventory}
          onClose={() => setSelectedInventory(null)}
        />
      )}

    </section>
  );
}

export default Inventory;
