import API_BASE_URL from '../config';
import { useCallback, useEffect, useState } from 'react';

const API_URL = 'http://127.0.0.1:8000';

const COLORS = {
  blue: '#2878df',
  green: '#15966a',
  orange: '#d69222',
  red: '#d45a42',
  purple: '#805ad5',
  gray: '#718096',
};

async function fetchData(endpoint) {
  const response = await fetch(`${API_URL}${endpoint}`);

  if (!response.ok) {
    throw new Error(`Request failed: ${endpoint} (${response.status})`);
  }

  return response.json();
}

function formatNumber(value) {
  return Number(value || 0).toLocaleString('en-IN', {
    maximumFractionDigits: 0,
  });
}

function formatINR(value) {
  return new Intl.NumberFormat('en-IN', {
    style: 'currency',
    currency: 'INR',
    maximumFractionDigits: 0,
  }).format(Number(value || 0));
}

function formatPercent(value) {
  return `${Number(value || 0).toFixed(2)}%`;
}

function MetricCard({ title, value, description, color }) {
  return (
    <div
      style={{
        background: '#ffffff',
        border: '1px solid #e5eaf1',
        borderRadius: 10,
        padding: '21px',
        minWidth: 0,
        boxShadow: '0 2px 7px rgba(20,36,58,0.03)',
      }}
    >
      <div
        style={{
          width: 34,
          height: 4,
          borderRadius: 5,
          background: color || COLORS.blue,
          marginBottom: 16,
        }}
      />

      <p style={{
        color: '#64748b',
        fontSize: 12,
        fontWeight: 600,
        margin: '0 0 12px',
      }}>
        {title}
      </p>

      <h2 style={{
        color: '#172b48',
        fontSize: 25,
        fontWeight: 700,
        margin: '0 0 10px',
        overflowWrap: 'anywhere',
      }}>
        {value}
      </h2>

      <p style={{
        color: '#8491a3',
        fontSize: 11,
        margin: 0,
        lineHeight: 1.5,
      }}>
        {description}
      </p>
    </div>
  );
}

function SectionCard({ title, description, children }) {
  return (
    <section
      style={{
        background: '#ffffff',
        border: '1px solid #e5eaf1',
        borderRadius: 10,
        padding: 22,
        minWidth: 0,
        marginBottom: 22,
      }}
    >
      <div style={{ marginBottom: 20 }}>
        <h2 style={{
          color: '#172b48',
          fontSize: 16,
          margin: '0 0 6px',
        }}>
          {title}
        </h2>

        {description && (
          <p style={{
            color: '#8491a3',
            fontSize: 11,
            lineHeight: 1.6,
            margin: 0,
          }}>
            {description}
          </p>
        )}
      </div>

      {children}
    </section>
  );
}

function DistributionList({ data, colors = [] }) {
  const entries = Object.entries(data || {});
  const total = entries.reduce(
    (sum, [, value]) => sum + Number(value || 0),
    0
  );

  if (!entries.length) {
    return (
      <p style={{ color: '#8491a3', fontSize: 12 }}>
        No distribution data available.
      </p>
    );
  }

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 15 }}>
      {entries
        .sort((a, b) => Number(b[1]) - Number(a[1]))
        .map(([label, value], index) => {
          const percentage = total
            ? (Number(value) / total) * 100
            : 0;

          const color = colors[index % colors.length] || COLORS.blue;

          return (
            <div key={label}>
              <div style={{
                display: 'flex',
                justifyContent: 'space-between',
                gap: 12,
                marginBottom: 7,
                fontSize: 12,
              }}>
                <span style={{
                  color: '#475569',
                  fontWeight: 600,
                }}>
                  {label}
                </span>

                <span style={{
                  color: '#172b48',
                  fontWeight: 700,
                  whiteSpace: 'nowrap',
                }}>
                  {formatNumber(value)} ({percentage.toFixed(1)}%)
                </span>
              </div>

              <div style={{
                height: 8,
                width: '100%',
                background: '#edf1f6',
                borderRadius: 10,
                overflow: 'hidden',
              }}>
                <div style={{
                  height: '100%',
                  width: `${percentage}%`,
                  background: color,
                  borderRadius: 10,
                  transition: 'width 0.3s ease',
                }} />
              </div>
            </div>
          );
        })}
    </div>
  );
}

function Dashboard() {
  const [overview, setOverview] = useState(null);
  const [financial, setFinancial] = useState(null);
  const [shipments, setShipments] = useState(null);
  const [inventory, setInventory] = useState(null);

  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [errors, setErrors] = useState({});
  const [lastUpdated, setLastUpdated] = useState(null);
  const [backendOnline, setBackendOnline] = useState(false);

  const loadDashboard = useCallback(async (isRefresh = false) => {
    if (isRefresh) {
      setRefreshing(true);
    } else {
      setLoading(true);
    }

    setErrors({});

    const endpoints = [
      {
        key: 'overview',
        url: '/analytics/overview',
        setter: setOverview,
      },
      {
        key: 'financial',
        url: '/analytics/financial',
        setter: setFinancial,
      },
      {
        key: 'shipments',
        url: '/shipments/stats',
        setter: setShipments,
      },
      {
        key: 'inventory',
        url: '/inventory/stats',
        setter: setInventory,
      },
    ];

    const results = await Promise.allSettled(
      endpoints.map((item) => fetchData(item.url))
    );

    const nextErrors = {};

    results.forEach((result, index) => {
      const endpoint = endpoints[index];

      if (result.status === 'fulfilled') {
        endpoint.setter(result.value);
      } else {
        nextErrors[endpoint.key] =
          result.reason?.message || 'Unable to load data.';
      }
    });

    try {
      await fetchData('/');
      setBackendOnline(true);
    } catch {
      setBackendOnline(false);
    }

    setErrors(nextErrors);
    setLastUpdated(new Date());
    setLoading(false);
    setRefreshing(false);
  }, []);

  useEffect(() => {
    loadDashboard();
  }, [loadDashboard]);

  const procurementValue = financial?.total_spend_inr ?? 0;

  const metrics = [
    {
      title: 'Purchase Orders',
      value: formatNumber(overview?.total_purchase_orders),
      description: 'Imported purchase order records',
      color: COLORS.blue,
    },
    {
      title: 'Suppliers',
      value: formatNumber(overview?.total_suppliers),
      description: 'Suppliers in the production dataset',
      color: COLORS.purple,
    },
    {
      title: 'Products',
      value: formatNumber(overview?.total_products),
      description: 'Registered product records',
      color: COLORS.green,
    },
    {
      title: 'Total Shipments',
      value: formatNumber(shipments?.total_shipments),
      description: 'Imported shipment records',
      color: COLORS.orange,
    },
    {
      title: 'Inventory Records',
      value: formatNumber(inventory?.total_inventory_records),
      description: 'Warehouse inventory records',
      color: COLORS.blue,
    },
    {
      title: 'Procurement Spend',
      value: formatINR(procurementValue),
      description: 'Total purchase order value, normalised to INR',
      color: COLORS.green,
    },
    {
      title: 'On-time Delivery',
      value: formatPercent(shipments?.on_time_arrival_rate),
      description: `${formatNumber(shipments?.on_time_arrivals)} on-time arrivals out of ${formatNumber(shipments?.actual_delivery_date_count)} shipments with actual delivery dates`,
      color: COLORS.green,
    },
    {
      title: 'Reorder Alerts',
      value: formatNumber(inventory?.at_or_below_reorder_level),
      description: 'Inventory records at or below reorder level',
      color: COLORS.red,
    },
  ];

  const shipmentStatusColors = [
    COLORS.green,
    COLORS.blue,
    COLORS.orange,
    COLORS.purple,
    COLORS.red,
  ];

  const inventoryStatusColors = [
    COLORS.green,
    COLORS.orange,
    COLORS.red,
    COLORS.purple,
    COLORS.blue,
  ];

  const topSuppliers = (
    financial?.supplier_wise_spend || []
  ).slice(0, 5);

  const monthlyTrend = financial?.monthly_procurement_trend || [];

  return (
    <section
      className="dashboard-content"
      style={{ maxWidth: 1600 }}
    >
      {/* Page heading */}
      <div className="page-heading">
        <div>
          <p style={{
            color: COLORS.blue,
            fontSize: 10,
            fontWeight: 800,
            letterSpacing: 1.5,
            margin: '0 0 7px',
          }}>
            SUPPLYIQ INTELLIGENCE
          </p>

          <h1>Executive Overview</h1>

          <p>
            A consolidated view of your supply chain operations and performance.
          </p>
        </div>

        <button
          type="button"
          className="primary-button"
          onClick={() => loadDashboard(true)}
          disabled={loading || refreshing}
        >
          {refreshing ? 'Refreshing...' : '↻ Refresh Data'}
        </button>
      </div>

      {/* Backend and refresh status */}
      <div style={{
        display: 'flex',
        alignItems: 'center',
        flexWrap: 'wrap',
        gap: 14,
        marginBottom: 22,
        color: '#64748b',
        fontSize: 11,
      }}>
        <span style={{
          display: 'inline-flex',
          alignItems: 'center',
          gap: 7,
          fontWeight: 700,
          color: backendOnline ? COLORS.green : COLORS.red,
        }}>
          <span style={{
            width: 8,
            height: 8,
            borderRadius: '50%',
            background: backendOnline ? COLORS.green : COLORS.red,
          }} />
          {backendOnline ? 'Backend Connected' : 'Backend Unavailable'}
        </span>

        <span>
          {lastUpdated
            ? `Last updated: ${lastUpdated.toLocaleTimeString('en-IN')}`
            : 'Loading dashboard data...'}
        </span>

        <span>
          Data source: Imported production worksheets
        </span>
      </div>

      {/* Loading */}
      {loading && (
        <div className="table-card">
          <p style={{ color: '#64748b', fontSize: 13 }}>
            Loading SupplyIQ dashboard data...
          </p>
        </div>
      )}

      {/* KPI cards */}
      <div style={{
        display: 'grid',
        gridTemplateColumns: 'repeat(auto-fit, minmax(210px, 1fr))',
        gap: 16,
        marginBottom: 25,
      }}>
        {metrics.map((metric) => (
          <MetricCard
            key={metric.title}
            {...metric}
          />
        ))}
      </div>

      {/* Data errors */}
      {Object.keys(errors).length > 0 && (
        <div style={{
          background: '#fff7ed',
          border: '1px solid #fed7aa',
          borderRadius: 9,
          padding: 15,
          marginBottom: 22,
        }}>
          <strong style={{
            color: '#9a3412',
            fontSize: 12,
          }}>
            Some dashboard data could not be loaded
          </strong>

          {Object.entries(errors).map(([key, message]) => (
            <p
              key={key}
              style={{
                color: '#9a3412',
                fontSize: 11,
                margin: '7px 0 0',
              }}
            >
              {key}: {message}
            </p>
          ))}
        </div>
      )}

      {/* Operational distributions */}
      <div style={{
        display: 'grid',
        gridTemplateColumns: 'repeat(auto-fit, minmax(290px, 1fr))',
        gap: 20,
        alignItems: 'stretch',
      }}>
        <SectionCard
          title="Purchase Order Status"
          description="Distribution of imported purchase orders by current status."
        >
          <DistributionList
            data={overview?.purchase_order_status}
            colors={[
              COLORS.green,
              COLORS.orange,
              COLORS.blue,
              COLORS.red,
              COLORS.purple,
              COLORS.gray,
            ]}
          />
        </SectionCard>

        <SectionCard
          title="Shipment Status"
          description="Operational shipment status. This is separate from date-based delivery performance."
        >
          <DistributionList
            data={shipments?.status_distribution}
            colors={shipmentStatusColors}
          />
        </SectionCard>

        <SectionCard
          title="Inventory Health"
          description="Inventory record distribution by stock status."
        >
          <DistributionList
            data={inventory?.status_distribution}
            colors={inventoryStatusColors}
          />
        </SectionCard>
      </div>

      {/* Delivery performance */}
      <SectionCard
        title="Shipment Delivery Performance"
        description="Delivery performance is calculated using expected and actual delivery dates."
      >
        <div style={{
          display: 'grid',
          gridTemplateColumns: 'repeat(auto-fit, minmax(150px, 1fr))',
          gap: 13,
        }}>
          {[
            {
              label: 'Delivered On Time',
              value: shipments?.on_time_arrivals,
              color: COLORS.green,
            },
            {
              label: 'Delivered Late',
              value: shipments?.late_arrivals,
              color: COLORS.red,
            },
            {
              label: 'Overdue - Not Delivered',
              value: shipments?.overdue_not_delivered,
              color: COLORS.orange,
            },
            {
              label: 'Not Yet Overdue',
              value: shipments?.not_yet_overdue,
              color: COLORS.blue,
            },
          ].map((item) => (
            <div
              key={item.label}
              style={{
                background: '#f8fafd',
                border: '1px solid #edf1f6',
                borderRadius: 8,
                padding: 16,
              }}
            >
              <div style={{
                width: 8,
                height: 8,
                borderRadius: '50%',
                background: item.color,
                marginBottom: 12,
              }} />

              <h3 style={{
                color: '#172b48',
                fontSize: 23,
                margin: '0 0 7px',
              }}>
                {formatNumber(item.value)}
              </h3>

              <p style={{
                color: '#64748b',
                fontSize: 11,
                lineHeight: 1.5,
                margin: 0,
              }}>
                {item.label}
              </p>
            </div>
          ))}
        </div>

        <p style={{
          color: '#8491a3',
          fontSize: 11,
          lineHeight: 1.6,
          margin: '17px 0 0',
        }}>
          On-time arrival rate uses only shipments with an actual delivery date
          and a valid expected delivery date. Open and overdue shipments are
          reported separately and are not included in that rate.
        </p>
      </SectionCard>

      {/* Financial insights */}
      <div style={{
        display: 'grid',
        gridTemplateColumns: 'repeat(auto-fit, minmax(290px, 1fr))',
        gap: 20,
        alignItems: 'stretch',
      }}>
        <SectionCard
          title="Top Suppliers by Procurement Spend"
          description="Highest supplier spend, converted to INR."
        >
          {topSuppliers.length === 0 ? (
            <p style={{ color: '#8491a3', fontSize: 12 }}>
              No supplier spend data available.
            </p>
          ) : (
            <div style={{
              display: 'flex',
              flexDirection: 'column',
              gap: 15,
            }}>
              {topSuppliers.map((supplier, index) => {
                const maximum = Number(
                  topSuppliers[0]?.spend_inr || 0
                );

                const percentage = maximum
                  ? (Number(supplier.spend_inr) / maximum) * 100
                  : 0;

                return (
                  <div key={supplier.supplier}>
                    <div style={{
                      display: 'flex',
                      justifyContent: 'space-between',
                      gap: 12,
                      marginBottom: 7,
                    }}>
                      <span style={{
                        color: '#475569',
                        fontSize: 11,
                        fontWeight: 600,
                        minWidth: 0,
                        overflowWrap: 'anywhere',
                      }}>
                        {index + 1}. {supplier.supplier}
                      </span>

                      <strong style={{
                        color: '#172b48',
                        fontSize: 11,
                        whiteSpace: 'nowrap',
                      }}>
                        {formatINR(supplier.spend_inr)}
                      </strong>
                    </div>

                    <div style={{
                      height: 7,
                      background: '#edf1f6',
                      borderRadius: 10,
                      overflow: 'hidden',
                    }}>
                      <div style={{
                        height: '100%',
                        width: `${percentage}%`,
                        background: COLORS.blue,
                        borderRadius: 10,
                      }} />
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </SectionCard>

        <SectionCard
          title="Monthly Procurement Trend"
          description="Monthly purchase order value in INR."
        >
          {monthlyTrend.length === 0 ? (
            <p style={{ color: '#8491a3', fontSize: 12 }}>
              No monthly procurement data available.
            </p>
          ) : (
            <div style={{
              display: 'flex',
              flexDirection: 'column',
              gap: 13,
            }}>
              {monthlyTrend.slice(-6).map((month) => {
                const maximum = Math.max(
                  ...monthlyTrend.map((item) =>
                    Number(item.spend_inr || 0)
                  ),
                  1
                );

                const percentage =
                  (Number(month.spend_inr || 0) / maximum) * 100;

                return (
                  <div key={month.month}>
                    <div style={{
                      display: 'flex',
                      justifyContent: 'space-between',
                      gap: 10,
                      marginBottom: 6,
                    }}>
                      <span style={{
                        color: '#475569',
                        fontSize: 11,
                        fontWeight: 600,
                      }}>
                        {month.month}
                      </span>

                      <strong style={{
                        color: '#172b48',
                        fontSize: 11,
                      }}>
                        {formatINR(month.spend_inr)}
                      </strong>
                    </div>

                    <div style={{
                      height: 7,
                      background: '#edf1f6',
                      borderRadius: 10,
                      overflow: 'hidden',
                    }}>
                      <div style={{
                        height: '100%',
                        width: `${percentage}%`,
                        background: COLORS.green,
                        borderRadius: 10,
                      }} />
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </SectionCard>
      </div>

      {/* Inventory summary */}
      <SectionCard
        title="Inventory Position"
        description="Current quantities across imported inventory records."
      >
        <div style={{
          display: 'grid',
          gridTemplateColumns: 'repeat(auto-fit, minmax(170px, 1fr))',
          gap: 14,
        }}>
          <div style={{
            background: '#f8fafd',
            borderRadius: 8,
            padding: 17,
          }}>
            <p style={{
              color: '#64748b',
              fontSize: 11,
              margin: '0 0 8px',
            }}>
              Available Quantity
            </p>
            <h3 style={{
              color: '#172b48',
              fontSize: 22,
              margin: 0,
            }}>
              {formatNumber(inventory?.total_available_quantity)}
            </h3>
          </div>

          <div style={{
            background: '#f8fafd',
            borderRadius: 8,
            padding: 17,
          }}>
            <p style={{
              color: '#64748b',
              fontSize: 11,
              margin: '0 0 8px',
            }}>
              Reserved Quantity
            </p>
            <h3 style={{
              color: '#172b48',
              fontSize: 22,
              margin: 0,
            }}>
              {formatNumber(inventory?.total_reserved_quantity)}
            </h3>
          </div>

          <div style={{
            background: '#fff7ed',
            border: '1px solid #fed7aa',
            borderRadius: 8,
            padding: 17,
          }}>
            <p style={{
              color: '#9a3412',
              fontSize: 11,
              margin: '0 0 8px',
            }}>
              At or Below Reorder Level
            </p>
            <h3 style={{
              color: '#c2410c',
              fontSize: 22,
              margin: 0,
            }}>
              {formatNumber(inventory?.at_or_below_reorder_level)}
            </h3>
          </div>
        </div>
      </SectionCard>

      {/* Dataset information */}
      <div style={{
        padding: '15px 18px',
        background: '#edf4ff',
        border: '1px solid #d9e7fb',
        borderRadius: 9,
        marginBottom: 20,
      }}>
        <h3 style={{
          color: '#1e3a5f',
          fontSize: 12,
          margin: '0 0 6px',
        }}>
          SupplyIQ Data Overview
        </h3>

        <p style={{
          color: '#526176',
          fontSize: 11,
          lineHeight: 1.7,
          margin: 0,
        }}>
          {formatNumber(overview?.total_records)} imported business records
          across the production worksheets. Financial values are displayed
          using the INR-normalised procurement amounts supplied by the
          Financial Analytics service.
        </p>
      </div>
    </section>
  );
}

export default Dashboard;
