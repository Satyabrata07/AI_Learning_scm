import API_BASE_URL from '../config';
import { useCallback, useEffect, useState } from 'react';

const API_URL = 'http://127.0.0.1:8000/shipments';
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

function formatMoney(value) {
  return new Intl.NumberFormat('en-IN', {
    style: 'currency',
    currency: 'INR',
    maximumFractionDigits: 0,
  }).format(Number(value || 0));
}

function StatusBadge({ status }) {
  const normalized = String(status || 'Unknown').toLowerCase();

  let className = 'ship-status-default';

  if (normalized === 'delivered') {
    className = 'ship-status-delivered';
  } else if (normalized.includes('partial')) {
    className = 'ship-status-transit';
  } else if (
    normalized.includes('transit') ||
    normalized.includes('shipped')
  ) {
    className = 'ship-status-transit';
  } else if (normalized.includes('booked')) {
    className = 'ship-status-pending';
  } else if (normalized.includes('delayed')) {
    className = 'ship-status-cancelled';
  }

  return (
    <span className={`ship-status ${className}`}>
      {status || 'Unknown'}
    </span>
  );
}

function MetricCard({ label, value, note, icon, tone, percentage }) {
  return (
    <article className="ship-metric">
      <div className={`ship-metric-icon ${tone}`}>{icon}</div>
      <p>{label}</p>
      <h2>
        {percentage
          ? `${Number(value || 0).toFixed(2)}%`
          : numberFormat.format(Number(value || 0))}
      </h2>
      <span>{note}</span>
    </article>
  );
}

function DeliveryBadge({ performance }) {
  if (performance === 'On Time') {
    return <span className="ship-on-time-badge">On Time</span>;
  }

  if (performance === 'Late') {
    return <span className="ship-delay-badge">Late Arrival</span>;
  }

  if (performance === 'Overdue - Not Delivered') {
    return <span className="ship-delay-badge">Overdue</span>;
  }

  return <span className="ship-neutral-badge">Not Yet Due</span>;
}

function ShipmentDetails({ shipment, onClose }) {
  if (!shipment) return null;

  const details = [
    ['Shipment ID', shipment.shipment_id],
    ['Purchase Order', shipment.po_id],
    ['Supplier', shipment.supplier],
    ['Supplier ID', shipment.supplier_id],
    ['Carrier', shipment.carrier],
    ['Tracking Number', shipment.tracking_number],
    ['Destination', shipment.destination],
    ['Shipment Status', shipment.shipment_status],
    ['Delivery Performance', shipment.delivery_performance],
    ['Shipment Date', formatDate(shipment.shipment_date)],
    ['Expected Delivery', formatDate(shipment.expected_delivery_date)],
    ['Actual Delivery', formatDate(shipment.actual_delivery_date)],
    ['Shipping Cost', formatMoney(shipment.shipping_cost_inr)],
  ];

  return (
    <div className="ship-modal-backdrop" onMouseDown={onClose}>
      <section
        className="ship-modal"
        role="dialog"
        aria-modal="true"
        aria-labelledby="shipment-detail-title"
        onMouseDown={(event) => event.stopPropagation()}
      >
        <div className="ship-modal-heading">
          <div>
            <span className="ship-eyebrow">SHIPMENT RECORD</span>
            <h2 id="shipment-detail-title">Shipment Details</h2>
            <p>{shipment.shipment_id}</p>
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
          <StatusBadge status={shipment.shipment_status} />
          <DeliveryBadge performance={shipment.delivery_performance} />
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

function Shipments() {
  const [shipments, setShipments] = useState([]);
  const [stats, setStats] = useState(null);
  const [total, setTotal] = useState(0);

  const [searchInput, setSearchInput] = useState('');
  const [search, setSearch] = useState('');
  const [status, setStatus] = useState('');
  const [delayedOnly, setDelayedOnly] = useState(false);

  const [page, setPage] = useState(0);
  const [selectedShipment, setSelectedShipment] = useState(null);

  const [loading, setLoading] = useState(true);
  const [detailLoading, setDetailLoading] = useState(false);
  const [error, setError] = useState('');

  const loadStats = useCallback(async () => {
    const response = await fetch(`${API_URL}/stats`);

    if (!response.ok) {
      throw new Error('Unable to load shipment statistics.');
    }

    const result = await response.json();
    setStats(result);
  }, []);

  const loadShipments = useCallback(async () => {
    try {
      setLoading(true);
      setError('');

      const params = new URLSearchParams({
        skip: String(page * PAGE_SIZE),
        limit: String(PAGE_SIZE),
      });

      if (search) params.set('search', search);
      if (status) params.set('status', status);
      if (delayedOnly) params.set('delayed_only', 'true');

      const response = await fetch(`${API_URL}?${params.toString()}`);

      if (!response.ok) {
        throw new Error('Unable to load shipments.');
      }

      const result = await response.json();

      setShipments(result.shipments || []);
      setTotal(Number(result.total || 0));
    } catch (err) {
      setError(err.message || 'Unable to connect to the shipment API.');
    } finally {
      setLoading(false);
    }
  }, [page, search, status, delayedOnly]);

  useEffect(() => {
    loadStats().catch((err) => {
      setError(err.message || 'Unable to load shipment statistics.');
    });
  }, [loadStats]);

  useEffect(() => {
    loadShipments();
  }, [loadShipments]);

  const applySearch = (event) => {
    event.preventDefault();
    setPage(0);
    setSearch(searchInput.trim());
  };

  const resetFilters = () => {
    setSearchInput('');
    setSearch('');
    setStatus('');
    setDelayedOnly(false);
    setPage(0);
  };

  const openDetails = async (shipmentId) => {
    try {
      setDetailLoading(true);

      const response = await fetch(
        `${API_URL}/${encodeURIComponent(shipmentId)}`
      );

      if (!response.ok) {
        throw new Error('Unable to load shipment details.');
      }

      const result = await response.json();
      setSelectedShipment(result);
    } catch (err) {
      setError(err.message || 'Unable to load shipment details.');
    } finally {
      setDetailLoading(false);
    }
  };

  const totalPages = Math.max(1, Math.ceil(total / PAGE_SIZE));
  const hasFilters = Boolean(search || status || delayedOnly);

  return (
    <section className="dashboard-content ship-page">

      {/* PAGE HEADER */}
      <div className="page-heading ship-heading">
        <div>
          <div className="ship-eyebrow">LOGISTICS MANAGEMENT</div>
          <h1>Shipments</h1>
          <p>
            Monitor shipment movements, carrier performance and delivery status.
          </p>
        </div>

        <div className="ship-live-indicator">
          <span />
          Live database data
        </div>
      </div>

      {stats && (
        <>
          {/* OPERATIONAL OVERVIEW */}
          <div className="ship-section-title">
            <div>
              <h2>Shipment overview</h2>
              <p>Operational status of all imported shipment records.</p>
            </div>
            <span className="ship-snapshot-tag">LIVE STATISTICS</span>
          </div>

          <div className="ship-metrics-grid">
            <MetricCard
              label="Total shipments"
              value={stats.total_shipments}
              note="All imported shipment records"
              icon="⇢"
              tone="blue"
            />

            <MetricCard
              label="Fully delivered"
              value={stats.fully_delivered_shipments}
              note="Status: Delivered"
              icon="✓"
              tone="green"
            />

            <MetricCard
              label="Partially delivered"
              value={stats.partially_delivered_shipments}
              note="Some goods received"
              icon="◷"
              tone="violet"
            />

            <MetricCard
              label="Delayed status"
              value={stats.delayed_status_shipments}
              note="Operational status: Delayed"
              icon="!"
              tone="amber"
            />
          </div>

          {/* DELIVERY PERFORMANCE */}
          <div className="ship-section-title">
            <div>
              <h2>Delivery performance</h2>
              <p>
                Performance based on expected and actual delivery dates.
              </p>
            </div>
            <span className="ship-snapshot-tag">
              {stats.on_time_arrival_rate}% ON-TIME ARRIVAL RATE
            </span>
          </div>

          <div className="ship-metrics-grid">
            <MetricCard
              label="On-time arrivals"
              value={stats.on_time_arrivals}
              note="Arrived on or before expected date"
              icon="✓"
              tone="green"
            />

            <MetricCard
              label="Late arrivals"
              value={stats.late_arrivals}
              note="Arrived after expected date"
              icon="!"
              tone="amber"
            />

            <MetricCard
              label="Overdue – Not delivered"
              value={stats.overdue_not_delivered}
              note="Expected date passed; no actual date"
              icon="◷"
              tone="violet"
            />

            <MetricCard
              label="Not yet overdue"
              value={stats.not_yet_overdue}
              note="No actual date; expected date not passed"
              icon="→"
              tone="blue"
            />
          </div>

          <p className="ship-performance-note">
            On-time arrival rate = {numberFormat.format(stats.on_time_arrivals)}
            {' / '}
            {numberFormat.format(stats.actual_delivery_date_count)}
            {' records with actual delivery dates. '}
            Partially delivered shipments are included in arrival performance.
          </p>

          {/* STATUS DISTRIBUTION */}
          <section className="ship-status-panel">
            <div className="ship-section-title">
              <div>
                <h2>Shipment status distribution</h2>
                <p>Number and percentage of shipments in each status.</p>
              </div>
            </div>

            <div className="ship-status-list">
              {Object.entries(stats.status_distribution || {}).map(
                ([label, count]) => {
                  const percentage = stats.total_shipments
                    ? (count / stats.total_shipments) * 100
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
        </>
      )}

      {/* SHIPMENT REGISTER */}
      <section className="ship-table-panel">
        <div className="ship-table-heading">
          <div>
            <h2>Shipment register</h2>
            <p>
              {numberFormat.format(total)} matching shipment records
            </p>
          </div>
          <span className="ship-snapshot-tag">SHIPMENT REGISTER</span>
        </div>

        <form className="ship-filters" onSubmit={applySearch}>
          <label className="ship-search-field">
            Search shipments
            <div className="ship-search-input">
              <span>⌕</span>
              <input
                type="search"
                placeholder="Shipment ID, PO, supplier, carrier..."
                value={searchInput}
                onChange={(event) => setSearchInput(event.target.value)}
              />
            </div>
          </label>

          <label>
            Shipment status
            <select
              value={status}
              onChange={(event) => {
                setStatus(event.target.value);
                setPage(0);
              }}
            >
              <option value="">All statuses</option>
              {Object.keys(stats?.status_distribution || {}).map((item) => (
                <option value={item} key={item}>{item}</option>
              ))}
            </select>
          </label>

          <button type="submit" className="ship-primary-button">
            Search
          </button>

          <button
            type="button"
            className={`ship-toggle-button ${delayedOnly ? 'selected' : ''}`}
            aria-pressed={delayedOnly}
            onClick={() => {
              setDelayedOnly((current) => !current);
              setPage(0);
            }}
          >
            ⚠ Late or overdue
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

        {error && (
          <div className="ship-error">
            <strong>Unable to load shipment data</strong>
            <span>{error}</span>
            <button
              type="button"
              onClick={() => {
                loadStats().catch(() => {});
                loadShipments();
              }}
            >
              Retry
            </button>
          </div>
        )}

        <div className="ship-table-wrap">
          <table className="ship-table">
            <thead>
              <tr>
                <th>Shipment ID</th>
                <th>Purchase Order</th>
                <th>Supplier</th>
                <th>Carrier</th>
                <th>Shipment Date</th>
                <th>Expected Delivery</th>
                <th>Status</th>
                <th>Delivery Performance</th>
                <th>Action</th>
              </tr>
            </thead>

            <tbody>
              {loading ? (
                <tr>
                  <td colSpan="9" className="ship-empty-cell">
                    Loading shipment records...
                  </td>
                </tr>
              ) : shipments.length === 0 ? (
                <tr>
                  <td colSpan="9" className="ship-empty-cell">
                    No shipment records found.
                  </td>
                </tr>
              ) : (
                shipments.map((shipment) => (
                  <tr key={shipment.shipment_id}>
                    <td>
                      <strong className="ship-id">
                        {shipment.shipment_id}
                      </strong>
                    </td>

                    <td>{shipment.po_id || '—'}</td>

                    <td>
                      <span className="ship-supplier">
                        {shipment.supplier || 'Unknown'}
                      </span>
                    </td>

                    <td>{shipment.carrier || '—'}</td>
                    <td>{formatDate(shipment.shipment_date)}</td>
                    <td>{formatDate(shipment.expected_delivery_date)}</td>

                    <td>
                      <StatusBadge status={shipment.shipment_status} />
                    </td>

                    <td>
                      <DeliveryBadge
                        performance={shipment.delivery_performance}
                      />
                    </td>

                    <td>
                      <button
                        type="button"
                        className="ship-view-button"
                        onClick={() => openDetails(shipment.shipment_id)}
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

            <span>Page {page + 1} of {totalPages}</span>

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
          Loading shipment details...
        </div>
      )}

      {selectedShipment && (
        <ShipmentDetails
          shipment={selectedShipment}
          onClose={() => setSelectedShipment(null)}
        />
      )}

    </section>
  );
}

export default Shipments;
