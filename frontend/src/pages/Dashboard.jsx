
import { useEffect, useState } from 'react';

const API_URL = 'http://127.0.0.1:8000';

function Dashboard() {
  const [backendMessage, setBackendMessage] = useState('');
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState('');
  const [orders, setOrders] = useState([]);

  // Dashboard statistics
  const [totalPurchaseOrders, setTotalPurchaseOrders] = useState(0);
  const [pendingPurchaseOrders, setPendingPurchaseOrders] = useState(0);
  const [approvedPurchaseOrders, setApprovedPurchaseOrders] = useState(0);

  // Calculate total procurement value from Purchase Orders
  const totalProcurementValue = orders.reduce((total, order) => {
    const amount = Number(
      String(order.amount).replace(/[$,]/g, '')
    );

    return total + (Number.isFinite(amount) ? amount : 0);
  }, 0);

  // Format currency
  const formatCurrency = (amount) => {
    return new Intl.NumberFormat('en-US', {
      style: 'currency',
      currency: 'USD',
      maximumFractionDigits: 0,
    }).format(amount);
  };

  // Dashboard KPI cards
  const summaryCards = [
    {
      title: 'Total Purchase Orders',
      value: loading ? '...' : totalPurchaseOrders.toLocaleString(),
      description: 'Live database records',
    },
    {
      title: 'Pending Purchase Orders',
      value: loading ? '...' : pendingPurchaseOrders.toLocaleString(),
      description: 'Awaiting approval',
    },
    {
      title: 'Approved Purchase Orders',
      value: loading ? '...' : approvedPurchaseOrders.toLocaleString(),
      description: 'Approved orders',
    },
    {
      title: 'Total Procurement Value',
      value: loading ? '...' : formatCurrency(totalProcurementValue),
      description: 'Calculated from Purchase Orders',
    },
  ];

  // Load Dashboard data from FastAPI
  useEffect(() => {
    async function loadDashboardData() {
      try {
        setLoading(true);
        setLoadError('');

        // Check backend connection
        const backendResponse = await fetch(`${API_URL}/`);

        if (!backendResponse.ok) {
          throw new Error('Backend connection failed');
        }

        const backendData = await backendResponse.json();
        setBackendMessage(backendData.message);

        // Retrieve all Purchase Orders
        const ordersResponse = await fetch(
          `${API_URL}/purchase-orders`
        );

        if (!ordersResponse.ok) {
          throw new Error('Unable to load Purchase Orders');
        }

        const ordersData = await ordersResponse.json();
        setOrders(ordersData);

        // Retrieve Purchase Order statistics
        const statsResponse = await fetch(
          `${API_URL}/purchase-orders/stats`
        );

        if (!statsResponse.ok) {
          throw new Error('Unable to load Purchase Order statistics');
        }

        const statsData = await statsResponse.json();

        // Update Dashboard statistics
        setTotalPurchaseOrders(
          statsData.total_purchase_orders
        );

        setPendingPurchaseOrders(
          statsData.pending_purchase_orders
        );

        setApprovedPurchaseOrders(
          statsData.approved_purchase_orders
        );

      } catch (error) {
        console.error('Dashboard loading error:', error);
        setLoadError(error.message);
        setBackendMessage('Unable to connect to backend');

      } finally {
        setLoading(false);
      }
    }

    loadDashboardData();
  }, []);

  return (
    <section className="dashboard-content">

      {/* Page Heading */}
      <div className="page-heading">
        <div>
          <h1>Supply Chain Dashboard</h1>
          <p>
            Monitor your supply chain operations in one place.
          </p>
        </div>
      </div>

      {/* KPI Summary Cards */}
      <section className="summary-grid">

        {summaryCards.map((card) => (
          <div className="summary-card" key={card.title}>
            <p>{card.title}</p>

            <h2>{card.value}</h2>

            <div className="card-footer">
              <span>{card.description}</span>
            </div>
          </div>
        ))}

      </section>

      {/* Purchase Orders Table */}
      <section className="table-card">

        <div className="page-heading">
          <div>
            <h2>Purchase Orders</h2>
            <p>
              Purchase Orders retrieved from your database.
            </p>
          </div>
        </div>

        {loading && (
          <p>Loading Purchase Orders...</p>
        )}

        {loadError && (
          <p className="error-message">
            {loadError}
          </p>
        )}

        {!loading && !loadError && orders.length === 0 && (
          <p>No Purchase Orders found.</p>
        )}

        {!loading && !loadError && orders.length > 0 && (
          <div className="table-container">

            <table>
              <thead>
                <tr>
                  <th>PO Number</th>
                  <th>Supplier</th>
                  <th>Date</th>
                  <th>Amount</th>
                  <th>Status</th>
                </tr>
              </thead>

              <tbody>
                {orders.map((order) => (
                  <tr key={order.id}>
                    <td>{order.id}</td>
                    <td>{order.supplier}</td>
                    <td>{order.date}</td>
                    <td>{order.amount}</td>
                    <td>
                      <span className="status">
                        {order.status}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>

          </div>
        )}

      </section>

      {/* Backend Connection Status */}
      <section className="table-card">

        <h2>System Status</h2>

        <div className="backend-status">
          <strong>Backend Connection:</strong>

          <p>
            {loading
              ? 'Connecting...'
              : loadError
                ? 'Connection or data loading failed'
                : backendMessage}
          </p>
        </div>

      </section>

    </section>
  );
}

export default Dashboard;
