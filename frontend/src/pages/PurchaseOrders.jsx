import API_BASE_URL from '../config';
import { useCallback, useEffect, useState } from 'react';

const API_URL = 'http://127.0.0.1:8000/purchase-orders/production';
const STATS_URL = `${API_URL}/stats`;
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

function formatMoney(value, currency = 'INR') {
  const amount = Number(value || 0);

  try {
    return new Intl.NumberFormat('en-IN', {
      style: 'currency',
      currency: currency || 'INR',
      maximumFractionDigits: 2,
    }).format(amount);
  } catch {
    return `${currency || 'INR'} ${numberFormat.format(amount)}`;
  }
}

function formatCurrencyCompact(value) {
  return new Intl.NumberFormat('en-IN', {
    style: 'currency',
    currency: 'INR',
    notation: 'compact',
    maximumFractionDigits: 2,
  }).format(Number(value || 0));
}

function StatusBadge({ status }) {
  const normalized = String(status || 'Unknown').toLowerCase();

  let className = 'po-status-default';

  if (normalized === 'completed') {
    className = 'po-status-completed';
  } else if (normalized === 'approved') {
    className = 'po-status-approved';
  } else if (normalized === 'pending') {
    className = 'po-status-pending';
  } else if (normalized === 'draft') {
    className = 'po-status-draft';
  } else if (normalized === 'rejected') {
    className = 'po-status-rejected';
  } else if (normalized.includes('partial')) {
    className = 'po-status-partial';
  }

  return (
    <span className={`po-status ${className}`}>
      {status || 'Unknown'}
    </span>
  );
}

function MetricCard({ label, value, note, icon, tone, money = false }) {
  return (
    <article className="ship-metric">
      <div className={`ship-metric-icon ${tone}`}>{icon}</div>
      <p>{label}</p>
      <h2>
        {money
          ? formatCurrencyCompact(value)
          : numberFormat.format(Number(value || 0))}
      </h2>
      <span>{note}</span>
    </article>
  );
}

function PurchaseOrderDetails({ order, onClose }) {
  if (!order) return null;

  const currency = order.currency || 'INR';

  const details = [
    ['Purchase Order ID', order.id],
    ['Supplier', order.supplier],
    ['Supplier ID', order.supplier_id],
    ['Order Date', formatDate(order.date)],
    ['Required Delivery Date', formatDate(order.required_delivery_date)],
    ['Buyer', order.buyer],
    ['Department', order.department],
    ['Status', order.status],
    ['Original Amount', formatMoney(order.original_amount ?? order.amount, currency)],
    ['Currency', currency],
    ['Exchange Rate to INR', order.exchange_rate_to_inr],
    ['Amount in INR', formatMoney(order.amount_inr ?? order.amount, 'INR')],
    ['Incoterms', order.incoterms],
    ['Payment Terms', order.payment_terms],
    ['Notes', order.notes],
  ];

  return (
    <div className="ship-modal-backdrop" onMouseDown={onClose}>
      <section
        className="ship-modal po-detail-modal"
        role="dialog"
        aria-modal="true"
        aria-labelledby="po-detail-title"
        onMouseDown={(event) => event.stopPropagation()}
      >
        <div className="ship-modal-heading">
          <div>
            <span className="ship-eyebrow">PROCUREMENT RECORD</span>
            <h2 id="po-detail-title">Purchase Order Details</h2>
            <p>{order.id}</p>
          </div>

          <button
            type="button"
            className="ship-close-button"
            onClick={onClose}
            aria-label="Close details"
          >
            ×
          </button>
        </div>

        <div className="po-detail-status">
          <StatusBadge status={order.status} />
          <span className="po-detail-amount">
            {formatMoney(order.amount_inr ?? order.amount, 'INR')}
          </span>
        </div>

        <div className="ship-detail-grid">
          {details.map(([label, value]) => (
            <div className="ship-detail-item" key={label}>
              <span>{label}</span>
              <strong>{value || '—'}</strong>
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

function PurchaseOrders() {
  const [orders, setOrders] = useState([]);
  const [stats, setStats] = useState(null);
  const [total, setTotal] = useState(0);

  const [searchInput, setSearchInput] = useState('');
  const [search, setSearch] = useState('');
  const [status, setStatus] = useState('');

  const [page, setPage] = useState(1);
  const [selectedOrder, setSelectedOrder] = useState(null);

  const [loading, setLoading] = useState(true);
  const [statsLoading, setStatsLoading] = useState(true);
  const [error, setError] = useState('');

  const loadStats = useCallback(async () => {
    try {
      setStatsLoading(true);

      const response = await fetch(STATS_URL);

      if (!response.ok) {
        throw new Error('Unable to load purchase order statistics.');
      }

      const result = await response.json();
      setStats(result);
    } catch (err) {
      setError(err.message || 'Unable to load purchase order statistics.');
    } finally {
      setStatsLoading(false);
    }
  }, []);

  const loadOrders = useCallback(async () => {
    try {
      setLoading(true);
      setError('');

      const params = new URLSearchParams({
        page: String(page),
        page_size: String(PAGE_SIZE),
      });

      if (search) params.set('search', search);
      if (status) params.set('status', status);

      const response = await fetch(`${API_URL}?${params.toString()}`);

      if (!response.ok) {
        const message = await response.text();
        throw new Error(message || 'Unable to load purchase orders.');
      }

      const result = await response.json();

      setOrders(result.items || []);
      setTotal(Number(result.total || 0));
    } catch (err) {
      setError(err.message || 'Unable to connect to the purchase order API.');
      setOrders([]);
      setTotal(0);
    } finally {
      setLoading(false);
    }
  }, [page, search, status]);

  useEffect(() => {
    loadStats();
  }, [loadStats]);

  useEffect(() => {
    loadOrders();
  }, [loadOrders]);

  const applySearch = (event) => {
    event.preventDefault();
    setPage(1);
    setSearch(searchInput.trim());
  };

  const resetFilters = () => {
    setSearchInput('');
    setSearch('');
    setStatus('');
    setPage(1);
  };

  const refreshData = () => {
    loadStats();
    loadOrders();
  };

  const totalPages = Math.max(1, Math.ceil(total / PAGE_SIZE));
  const hasFilters = Boolean(search || status);

  const statusDistribution = stats?.status_distribution || {};
  const currencyDistribution = stats?.currency_distribution || {};

  return (
    <section className="dashboard-content ship-page po-page">

      {/* PAGE HEADER */}
      <div className="page-heading ship-heading">
        <div>
          <div className="ship-eyebrow">PROCUREMENT MANAGEMENT</div>
          <h1>Purchase Orders</h1>
          <p>
            Monitor procurement activity, supplier orders and purchasing commitments.
          </p>
        </div>

        <div className="po-header-actions">
          <div className="ship-live-indicator">
            <span />
            Production database
          </div>

          <button
            type="button"
            className="po-refresh-button"
            onClick={refreshData}
            disabled={loading || statsLoading}
          >
            ↻ Refresh
          </button>
        </div>
      </div>

      {/* ERROR MESSAGE */}
      {error && (
        <div className="ship-error">
          <strong>Unable to load purchase order data</strong>
          <span>{error}</span>
          <button type="button" onClick={refreshData}>
            Retry
          </button>
        </div>
      )}

      {/* PROCUREMENT OVERVIEW */}
      <div className="ship-section-title">
        <div>
          <h2>Procurement overview</h2>
          <p>Summary of all imported purchase order records.</p>
        </div>
        <span className="ship-snapshot-tag">LIVE STATISTICS</span>
      </div>

      <div className="ship-metrics-grid">
        <MetricCard
          label="Total purchase orders"
          value={stats?.total_purchase_orders}
          note="All imported PO records"
          icon="▤"
          tone="blue"
        />

        <MetricCard
          label="Total procurement value"
          value={stats?.total_procurement_value_inr}
          note="Normalised value in INR"
          icon="₹"
          tone="green"
          money
        />

        <MetricCard
          label="Pending approvals"
          value={stats?.pending_approvals}
          note="Draft and Pending orders"
          icon="◷"
          tone="amber"
        />

        <MetricCard
          label="Completed orders"
          value={stats?.completed_orders}
          note="Orders marked Completed"
          icon="✓"
          tone="violet"
        />
      </div>

      {/* STATUS DISTRIBUTION */}
      <section className="ship-status-panel po-status-panel">
        <div className="ship-section-title">
          <div>
            <h2>Purchase order status distribution</h2>
            <p>Breakdown of purchase orders by their current status.</p>
          </div>
        </div>

        {statsLoading ? (
          <p className="po-loading-note">Loading procurement statistics...</p>
        ) : (
          <div className="ship-status-list">
            {Object.entries(statusDistribution).map(([label, count]) => {
              const percentage = stats?.total_purchase_orders
                ? (Number(count) / Number(stats.total_purchase_orders)) * 100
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
                      className="ship-status-fill po-status-fill"
                      style={{ width: `${percentage}%` }}
                    />
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </section>

      {/* CURRENCY DISTRIBUTION */}
      <section className="ship-status-panel po-currency-panel">
        <div className="ship-section-title">
          <div>
            <h2>Purchase order currency mix</h2>
            <p>Number of purchase orders recorded in each transaction currency.</p>
          </div>
        </div>

        {statsLoading ? (
          <p className="po-loading-note">Loading currency statistics...</p>
        ) : (
          <div className="po-currency-list">
            {Object.entries(currencyDistribution).map(([currency, count]) => {
              const totalOrders = Number(stats?.total_purchase_orders || 0);
              const percentage = totalOrders
                ? (Number(count) / totalOrders) * 100
                : 0;

              return (
                <div className="po-currency-item" key={currency}>
                  <div>
                    <strong>{currency}</strong>
                    <span>{numberFormat.format(count)} orders</span>
                  </div>
                  <div className="po-currency-track">
                    <div style={{ width: `${percentage}%` }} />
                  </div>
                  <small>{percentage.toFixed(1)}%</small>
                </div>
              );
            })}
          </div>
        )}
      </section>

      {/* PURCHASE ORDER REGISTER */}
      <section className="ship-table-panel po-table-panel">
        <div className="ship-table-heading">
          <div>
            <h2>Purchase order register</h2>
            <p>
              {numberFormat.format(total)} matching purchase order records
            </p>
          </div>
          <span className="ship-snapshot-tag">PRODUCTION REGISTER</span>
        </div>

        {/* FILTERS */}
        <form className="ship-filters po-filters" onSubmit={applySearch}>
          <label className="ship-search-field">
            Search purchase orders
            <div className="ship-search-input">
              <span>⌕</span>
              <input
                type="search"
                placeholder="PO number, supplier, buyer, department..."
                value={searchInput}
                onChange={(event) => setSearchInput(event.target.value)}
              />
            </div>
          </label>

          <label>
            Purchase order status
            <select
              value={status}
              onChange={(event) => {
                setStatus(event.target.value);
                setPage(1);
              }}
            >
              <option value="">All statuses</option>
              {Object.keys(statusDistribution).map((item) => (
                <option value={item} key={item}>
                  {item}
                </option>
              ))}
            </select>
          </label>

          <button type="submit" className="ship-primary-button">
            Search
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

        {/* TABLE */}
        <div className="ship-table-wrap">
          <table className="ship-table po-table">
            <thead>
              <tr>
                <th>PO Number</th>
                <th>Supplier</th>
                <th>Order Date</th>
                <th>Buyer</th>
                <th>Department</th>
                <th>Amount (INR)</th>
                <th>Currency</th>
                <th>Status</th>
                <th>Action</th>
              </tr>
            </thead>

            <tbody>
              {loading ? (
                <tr>
                  <td colSpan="9" className="ship-empty-cell">
                    Loading purchase order records...
                  </td>
                </tr>
              ) : orders.length === 0 ? (
                <tr>
                  <td colSpan="9" className="ship-empty-cell">
                    No purchase order records found.
                  </td>
                </tr>
              ) : (
                orders.map((order) => (
                  <tr key={order.id}>
                    <td>
                      <strong className="po-id">{order.id}</strong>
                    </td>

                    <td>
                      <span className="po-supplier">
                        {order.supplier || 'Unknown'}
                      </span>
                    </td>

                    <td>{formatDate(order.date)}</td>
                    <td>{order.buyer || '—'}</td>
                    <td>{order.department || '—'}</td>

                    <td className="po-amount">
                      {formatMoney(order.amount_inr ?? order.amount, 'INR')}
                    </td>

                    <td>
                      <span className="po-currency-tag">
                        {order.currency || 'INR'}
                      </span>
                    </td>

                    <td>
                      <StatusBadge status={order.status} />
                    </td>

                    <td>
                      <button
                        type="button"
                        className="ship-view-button"
                        onClick={() => setSelectedOrder(order)}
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
            Showing {total === 0 ? 0 : (page - 1) * PAGE_SIZE + 1}
            {' – '}
            {Math.min(page * PAGE_SIZE, total)}
            {' of '}
            {numberFormat.format(total)}
          </span>

          <div>
            <button
              type="button"
              disabled={page <= 1 || loading}
              onClick={() => setPage((current) => Math.max(1, current - 1))}
            >
              Previous
            </button>

            <span>
              Page {page} of {totalPages}
            </span>

            <button
              type="button"
              disabled={page >= totalPages || loading}
              onClick={() => setPage((current) => current + 1)}
            >
              Next
            </button>
          </div>
        </div>
      </section>

      {/* DETAILS MODAL */}
      {selectedOrder && (
        <PurchaseOrderDetails
          order={selectedOrder}
          onClose={() => setSelectedOrder(null)}
        />
      )}

    </section>
  );
}

export default PurchaseOrders;
