import { useEffect, useMemo, useState } from 'react';
import API_BASE_URL from '../config';
const API_URL = 'http://127.0.0.1:8000/analytics/financial';

const numberFormat = new Intl.NumberFormat('en-IN', {
  maximumFractionDigits: 0,
});
const money = (value) => `₹${numberFormat.format(Number(value || 0))}`;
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

function MonthlyChart({ data }) {
  if (!data.length) return <div className="chart-empty">No monthly data for this filter.</div>;
  const width = 720;
  const height = 260;
  const left = 58;
  const right = 18;
  const top = 18;
  const bottom = 42;
  const max = Math.max(...data.map((item) => item.spend_inr), 1);
  const chartHeight = height - top - bottom;
  const slot = (width - left - right) / data.length;
  const barWidth = Math.min(34, slot * 0.58);
  const labels = data.map((item) => item.month.slice(5));
  return (
    <div className="svg-chart-wrap">
      <svg className="monthly-svg" viewBox={`0 0 ${width} ${height}`} role="img" aria-label="Monthly procurement spend bar chart">
        {[0, 0.25, 0.5, 0.75, 1].map((fraction) => {
          const y = top + chartHeight * (1 - fraction);
          return (
            <g key={fraction}>
              <line x1={left} x2={width - right} y1={y} y2={y} className="chart-gridline" />
              <text x={left - 9} y={y + 4} textAnchor="end" className="chart-axis-label">
                {shortMoney(max * fraction)}
              </text>
            </g>
          );
        })}
        {data.map((item, index) => {
          const barHeight = (item.spend_inr / max) * chartHeight;
          const x = left + index * slot + (slot - barWidth) / 2;
          const y = top + chartHeight - barHeight;
          return (
            <g key={item.month}>
              <rect x={x} y={y} width={barWidth} height={barHeight} rx="5" className="monthly-bar">
                <title>{`${item.month}: ${money(item.spend_inr)}`}</title>
              </rect>
              <text x={x + barWidth / 2} y={height - 15} textAnchor="middle" className="chart-axis-label">{labels[index]}</text>
            </g>
          );
        })}
      </svg>
      <div className="chart-footnote">Spend shown in INR · Month based on Purchase Order date</div>
    </div>
  );
}

function SupplierChart({ data }) {
  const topSuppliers = data.slice(0, 10);
  const max = Math.max(...topSuppliers.map((item) => item.spend_inr), 1);
  if (!topSuppliers.length) return <div className="chart-empty">No supplier data for this filter.</div>;
  return (
    <div className="supplier-bars">
      {topSuppliers.map((supplier, index) => (
        <div className="supplier-bar-row" key={supplier.supplier}>
          <div className="supplier-bar-label">
            <span className="supplier-rank">{String(index + 1).padStart(2, '0')}</span>
            <span title={supplier.supplier}>{supplier.supplier}</span>
            <strong>{shortMoney(supplier.spend_inr)}</strong>
          </div>
          <div className="supplier-track">
            <div className="supplier-fill" style={{ width: `${(supplier.spend_inr / max) * 100}%` }} />
          </div>
        </div>
      ))}
    </div>
  );
}

function CurrencyBreakdown({ data }) {
  const formatOriginal = (value, currency) => new Intl.NumberFormat('en-IN', {
    style: 'currency',
    currency,
    maximumFractionDigits: 0,
  }).format(value || 0);
  if (!data.length) return <div className="chart-empty">No currency data for this filter.</div>;
  const max = Math.max(...data.map((item) => item.original_amount), 1);
  return (
    <div className="currency-list">
      {data.map((item) => (
        <div className="currency-row" key={item.currency}>
          <div className="currency-topline">
            <span className="currency-code">{item.currency}</span>
            <strong>{formatOriginal(item.original_amount, item.currency)}</strong>
          </div>
          <div className="currency-track">
            <div className="currency-fill" style={{ width: `${(item.original_amount / max) * 100}%` }} />
          </div>
        </div>
      ))}
      <p className="currency-note">Each amount is shown in its original currency. Different currencies are not added together.</p>
    </div>
  );
}

function FinancialAnalytics() {
  const [report, setReport] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [startDate, setStartDate] = useState('');
  const [endDate, setEndDate] = useState('');
  const [supplierFilter, setSupplierFilter] = useState('All');

  useEffect(() => {
    let active = true;
    async function loadFinancialData() {
      try {
        setLoading(true);
        setError('');
        const response = await fetch(API_URL);
        if (!response.ok) {
          const detail = await response.json().catch(() => ({}));
          throw new Error(detail.detail || 'Unable to load financial analytics.');
        }
        const result = await response.json();
        if (active) setReport(result);
      } catch (err) {
        if (active) setError(err.message || 'Unable to connect to the analytics API.');
      } finally {
        if (active) setLoading(false);
      }
    }
    loadFinancialData();
    return () => { active = false; };
  }, []);

  const suppliers = useMemo(
    () => (report?.supplier_wise_spend || []).map((item) => item.supplier).sort(),
    [report]
  );

  const filtered = useMemo(() => {
    if (!report) return { orders: 0, spend: 0, average: 0, suppliers: [], months: [], currencies: [] };
    const supplierSet = supplierFilter === 'All' ? null : supplierFilter;
    // API currently returns monthly/supplier aggregates, not individual PO rows.
    // Supplier filtering can be applied to supplier totals; date filtering applies to monthly trend.
    const monthly = (report.monthly_procurement_trend || []).filter((item) => {
      const monthStart = `${item.month}-01`;
      const monthEnd = `${item.month}-31`;
      return (!startDate || monthEnd >= startDate) && (!endDate || monthStart <= endDate);
    });
    const supplierRows = (report.supplier_wise_spend || []).filter(
      (item) => !supplierSet || item.supplier === supplierSet
    );
    const supplierSpend = supplierRows.reduce((sum, item) => sum + Number(item.spend_inr || 0), 0);
    const spend = supplierSet ? supplierSpend : (startDate || endDate)
      ? monthly.reduce((sum, item) => sum + Number(item.spend_inr || 0), 0)
      : Number(report.total_spend_inr || 0);
    const selectedSupplierSpend = supplierSet ? supplierSpend : null;
    return {
      orders: supplierSet || startDate || endDate ? null : Number(report.total_purchase_orders || 0),
      spend: selectedSupplierSpend !== null ? selectedSupplierSpend : spend,
      average: supplierSet || startDate || endDate ? null : Number(report.average_po_value_inr || 0),
      suppliers: supplierRows,
      months: monthly,
      currencies: supplierSet || startDate || endDate ? [] : (report.currency_wise_spend || []),
    };
  }, [report, startDate, endDate, supplierFilter]);

  const filterActive = Boolean(startDate || endDate || supplierFilter !== 'All');
  const resetFilters = () => {
    setStartDate('');
    setEndDate('');
    setSupplierFilter('All');
  };

  if (loading) {
    return <section className="dashboard-content"><div className="finance-loading"><div className="loading-spinner" /><h2>Preparing financial analytics</h2><p>Fetching procurement data from SupplyIQ.</p></div></section>;
  }

  if (error) {
    return (
      <section className="dashboard-content">
        <div className="page-heading"><div><h1>Financial Analytics</h1><p>Procurement spend and supplier performance.</p></div></div>
        <div className="finance-error"><strong>Unable to load analytics</strong><p>{error}</p><button className="primary-button" onClick={() => window.location.reload()}>Retry</button><small>Check that the FastAPI backend is running and /analytics/financial is available.</small></div>
      </section>
    );
  }

  return (
    <section className="dashboard-content finance-page">
      <div className="page-heading finance-heading">
        <div>
          <div className="eyebrow">PROCUREMENT INTELLIGENCE</div>
          <h1>Financial Analytics</h1>
          <p>Understand procurement spend, supplier exposure and currency distribution.</p>
        </div>
        <div className="live-indicator"><span /> Live database data</div>
      </div>

      <section className="finance-filter-panel">
        <div className="filter-heading">
          <div><strong>Report filters</strong><span>Refine the procurement view</span></div>
          {filterActive && <button type="button" className="clear-filters" onClick={resetFilters}>Clear filters ↺</button>}
        </div>
        <div className="finance-filters">
          <label>Start date<input type="date" value={startDate} max={endDate || undefined} onChange={(event) => setStartDate(event.target.value)} /></label>
          <label>End date<input type="date" value={endDate} min={startDate || undefined} onChange={(event) => setEndDate(event.target.value)} /></label>
          <label className="supplier-filter">Supplier<select value={supplierFilter} onChange={(event) => setSupplierFilter(event.target.value)}><option value="All">All suppliers</option>{suppliers.map((supplier) => <option key={supplier} value={supplier}>{supplier}</option>)}</select></label>
        </div>
        {filterActive && <p className="filter-note">Date filters affect the monthly trend. Supplier filter affects supplier spend. The API currently returns summary data rather than individual PO records, so filtered totals and counts are not presented as full-dataset KPIs.</p>}
      </section>

      <div className="finance-section-title"><div><h2>Procurement snapshot</h2><p>Overall totals from the imported Purchase Orders.</p></div><span className="snapshot-tag">INR normalized</span></div>
      <section className="finance-metrics-grid">
        <MetricCard label="Total procurement spend" value={shortMoney(report.total_spend_inr)} note={money(report.total_spend_inr)} icon="₹" tone="blue" />
        <MetricCard label="Average PO value" value={shortMoney(report.average_po_value_inr)} note="Across all purchase orders" icon="∅" tone="violet" />
        <MetricCard label="Total purchase orders" value={numberFormat.format(report.total_purchase_orders)} note="Imported PO records" icon="▤" tone="amber" />
        <MetricCard label="Suppliers with spend" value={numberFormat.format(report.supplier_wise_spend?.length || 0)} note="Suppliers represented in PO data" icon="♧" tone="green" />
      </section>

      <section className="finance-chart-grid">
        <article className="finance-panel monthly-panel">
          <div className="panel-heading"><div><h2>Monthly procurement trend</h2><p>Purchase order value by month</p></div><span className="panel-unit">₹ INR</span></div>
          <MonthlyChart data={filtered.months} />
        </article>
        <article className="finance-panel currency-panel">
          <div className="panel-heading"><div><h2>Currency breakdown</h2><p>Original PO value by currency</p></div><span className="panel-unit">7 currencies</span></div>
          {filterActive ? <div className="filter-placeholder">Currency totals are shown for the complete dataset. Clear filters to view the breakdown.</div> : <CurrencyBreakdown data={filtered.currencies} />}
        </article>
      </section>

      <section className="finance-panel supplier-panel">
        <div className="panel-heading"><div><h2>Supplier procurement spend</h2><p>{supplierFilter === 'All' ? 'Top 10 suppliers ranked by total PO value in INR' : `Procurement spend for ${supplierFilter}`}</p></div><span className="panel-unit">₹ INR</span></div>
        <SupplierChart data={filtered.suppliers.slice(0, supplierFilter === 'All' ? 10 : 1)} />
      </section>

      <div className="finance-disclaimer"><span>ⓘ</span><p><strong>Data interpretation:</strong> Consolidated procurement spend uses the dataset's INR-normalized <code>amount</code> field. Currency breakdown uses <code>original_amount</code> and keeps each currency separate. Date filtering is based on the monthly aggregates returned by the API.</p></div>
    </section>
  );
}

export default FinancialAnalytics;
