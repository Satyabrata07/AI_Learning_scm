import API_BASE_URL from '../config';
import { useEffect, useState } from 'react';

const API_URL = 'http://127.0.0.1:8000/cost-analysis/overview';

const numberFormat = new Intl.NumberFormat('en-IN', {
  maximumFractionDigits: 0,
});

const money = (value) =>
  `₹${numberFormat.format(Number(value || 0))}`;

const shortMoney = (value) => {
  const amount = Number(value || 0);

  if (amount >= 10000000) return `₹${(amount / 10000000).toFixed(2)} Cr`;
  if (amount >= 100000) return `₹${(amount / 100000).toFixed(2)} L`;

  return money(amount);
};

function MetricCard({ label, value, note, icon, tone }) {
  return (
    <article className="finance-metric">
      <div className={`metric-icon ${tone}`}>{icon}</div>
      <p>{label}</p>
      <h2>{value}</h2>
      <span>{note}</span>
    </article>
  );
}

function CostBarChart({ data, nameKey, valueKey, emptyMessage }) {
  if (!data?.length) {
    return <div className="chart-empty">{emptyMessage}</div>;
  }

  const max = Math.max(
    ...data.map((item) => Number(item[valueKey] || 0)),
    1
  );

  return (
    <div className="supplier-bars">
      {data.map((item, index) => {
        const value = Number(item[valueKey] || 0);

        return (
          <div className="supplier-bar-row" key={item[nameKey] || index}>
            <div className="supplier-bar-label">
              <span className="supplier-rank">
                {String(index + 1).padStart(2, '0')}
              </span>

              <span title={item[nameKey]}>
                {item[nameKey] || 'Unknown'}
              </span>

              <strong>{shortMoney(value)}</strong>
            </div>

            <div className="supplier-track">
              <div
                className="supplier-fill"
                style={{ width: `${(value / max) * 100}%` }}
              />
            </div>
          </div>
        );
      })}
    </div>
  );
}

function CostAnalysis() {
  const [report, setReport] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  async function loadCostData() {
    try {
      setLoading(true);
      setError('');

      const response = await fetch(API_URL);

      if (!response.ok) {
        const detail = await response.json().catch(() => ({}));
        throw new Error(
          detail.detail || 'Unable to load cost analysis.'
        );
      }

      const result = await response.json();
      setReport(result);

    } catch (err) {
      setError(err.message || 'Unable to connect to Cost Analysis API.');
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadCostData();
  }, []);

  if (loading) {
    return (
      <section className="dashboard-content">
        <div className="finance-loading">
          <div className="loading-spinner" />
          <h2>Preparing cost analysis</h2>
          <p>Fetching procurement and logistics costs.</p>
        </div>
      </section>
    );
  }

  if (error) {
    return (
      <section className="dashboard-content">
        <div className="page-heading">
          <div>
            <h1>Cost Analysis</h1>
            <p>Procurement and logistics cost intelligence.</p>
          </div>
        </div>

        <div className="finance-error">
          <strong>Unable to load cost analysis</strong>
          <p>{error}</p>
          <button className="primary-button" onClick={loadCostData}>
            Retry
          </button>
          <small>
            Check that the FastAPI backend is running and
            /cost-analysis/overview is available.
          </small>
        </div>
      </section>
    );
  }

  const departments = report.department_wise_cost || [];
  const categories = report.category_wise_cost || [];

  const shipping = report.shipping_cost_analysis || {};
  const carriers = shipping.carrier_wise_cost || [];

  const totalDepartmentSpend = departments.reduce(
    (sum, item) => sum + Number(item.spend_inr || 0),
    0
  );

  const totalCategorySpend = categories.reduce(
    (sum, item) => sum + Number(item.spend_inr || 0),
    0
  );

  const totalShippingCost = Number(
    shipping.total_shipping_cost_inr || 0
  );

  return (
    <section className="dashboard-content finance-page">

      <div className="page-heading finance-heading">
        <div>
          <div className="eyebrow">PROCUREMENT INTELLIGENCE</div>
          <h1>Cost Analysis</h1>
          <p>
            Analyse procurement expenses, product costs and logistics spending.
          </p>
        </div>

        <div className="live-indicator">
          <span />
          Live database data
        </div>
      </div>

      <div className="finance-section-title">
        <div>
          <h2>Cost overview</h2>
          <p>Consolidated cost insights from imported supply chain data.</p>
        </div>
        <span className="snapshot-tag">INR</span>
      </div>

      <section className="finance-metrics-grid">

        <MetricCard
          label="Department procurement cost"
          value={shortMoney(totalDepartmentSpend)}
          note={money(totalDepartmentSpend)}
          icon="₹"
          tone="blue"
        />

        <MetricCard
          label="Product category cost"
          value={shortMoney(totalCategorySpend)}
          note={money(totalCategorySpend)}
          icon="▦"
          tone="violet"
        />

        <MetricCard
          label="Total shipping cost"
          value={shortMoney(totalShippingCost)}
          note={money(totalShippingCost)}
          icon="⇢"
          tone="amber"
        />

        <MetricCard
          label="Total shipments"
          value={numberFormat.format(shipping.shipment_count || 0)}
          note="Imported shipment records"
          icon="▤"
          tone="green"
        />

      </section>

      <section className="finance-chart-grid">

        <article className="finance-panel">
          <div className="panel-heading">
            <div>
              <h2>Department-wise cost</h2>
              <p>Procurement spend by department</p>
            </div>
            <span className="panel-unit">₹ INR</span>
          </div>

          <CostBarChart
            data={departments}
            nameKey="department"
            valueKey="spend_inr"
            emptyMessage="No department cost data available."
          />
        </article>

        <article className="finance-panel">
          <div className="panel-heading">
            <div>
              <h2>Product category cost</h2>
              <p>Procurement value by product category</p>
            </div>
            <span className="panel-unit">₹ INR</span>
          </div>

          <CostBarChart
            data={categories}
            nameKey="category"
            valueKey="spend_inr"
            emptyMessage="No product category data available."
          />
        </article>

      </section>

      <section className="finance-panel supplier-panel">
        <div className="panel-heading">
          <div>
            <h2>Shipping cost analysis</h2>
            <p>Logistics expenses by transportation carrier</p>
          </div>
          <span className="panel-unit">₹ INR</span>
        </div>

        <CostBarChart
          data={carriers}
          nameKey="carrier"
          valueKey="shipping_cost_inr"
          emptyMessage="No carrier cost data available."
        />
      </section>

      <div className="finance-disclaimer">
        <span>ⓘ</span>
        <p>
          <strong>Data interpretation:</strong> Department costs are calculated
          from Purchase Orders. Product category costs use PO line-item values.
          Shipping costs are calculated separately from Shipments.
          These are different cost views and should not be added together
          without checking for overlapping procurement values.
        </p>
      </div>

    </section>
  );
}

export default CostAnalysis;
