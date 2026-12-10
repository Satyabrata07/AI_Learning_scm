
import { useEffect, useState } from 'react';

const API_URL = 'http://127.0.0.1:8000/purchase-orders';

function PurchaseOrders() {
  const [orders, setOrders] = useState([]);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState('');

  const [searchTerm, setSearchTerm] = useState('');
  const [selectedStatus, setSelectedStatus] = useState('All');

  const [showForm, setShowForm] = useState(false);
  const [editingOrderId, setEditingOrderId] = useState(null);

  const [formData, setFormData] = useState({
    id: '',
    supplier: '',
    date: '',
    amount: '',
    status: 'Pending',
    notes: '',
  });

  // GET: Load Purchase Orders from database
  async function fetchOrders() {
    try {
      const response = await fetch(API_URL);

      if (!response.ok) {
        throw new Error('Unable to load purchase orders');
      }

      const data = await response.json();

      setOrders(data);
      setLoadError('');
    } catch (error) {
      console.error('Error loading purchase orders:', error);
      setLoadError('Unable to load purchase orders from backend');
    } finally {
      setLoading(false);
    }
  }

  // Load orders when the page opens
  useEffect(() => {
    fetchOrders();
  }, []);

  // Search and status filtering
  const filteredOrders = orders.filter((po) => {
    const matchesSearch =
      po.id.toLowerCase().includes(searchTerm.toLowerCase()) ||
      po.supplier.toLowerCase().includes(searchTerm.toLowerCase());

    const matchesStatus =
      selectedStatus === 'All' || po.status === selectedStatus;

    return matchesSearch && matchesStatus;
  });

  // Reset the form
  function resetForm() {
    setFormData({
      id: '',
      supplier: '',
      date: '',
      amount: '',
      status: 'Pending',
      notes: '',
    });

    setEditingOrderId(null);
    setShowForm(false);
  }

  // Open the Create Purchase Order form
  function handleCreateOrder() {
    resetForm();
    setShowForm(true);
  }

  // POST / PUT: Create or update Purchase Order
  async function handleSaveOrder() {
    if (
      !formData.id.trim() ||
      !formData.supplier.trim() ||
      !formData.date ||
      !formData.amount ||
      Number(formData.amount) <= 0
    ) {
      alert('Please fill in all required fields with valid values.');
      return;
    }

    // Check duplicate PO number
    const duplicateOrder = orders.some(
      (po) =>
        po.id !== editingOrderId &&
        po.id.trim().toLowerCase() ===
          formData.id.trim().toLowerCase()
    );

    if (duplicateOrder) {
      alert('This Purchase Order number already exists!');
      return;
    }

    // Prepare data for FastAPI
    const orderData = {
      id: formData.id.trim(),
      supplier: formData.supplier.trim(),
      date: formData.date,
      amount: Number(formData.amount),
      status: formData.status,
      notes: formData.notes.trim() || null,
    };

    try {
      const isEditing = Boolean(editingOrderId);

      const url = isEditing
        ? `${API_URL}/${encodeURIComponent(editingOrderId)}`
        : API_URL;

      const response = await fetch(url, {
        method: isEditing ? 'PUT' : 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(orderData),
      });

      const result = await response.json();

      if (!response.ok) {
        throw new Error(
          result.detail || 'Unable to save Purchase Order'
        );
      }

      alert(
        isEditing
          ? 'Purchase Order updated successfully!'
          : 'Purchase Order created successfully!'
      );

      resetForm();

      // Reload the latest records from SQLite
      await fetchOrders();

    } catch (error) {
      console.error('Error saving Purchase Order:', error);
      alert(error.message || 'Failed to save Purchase Order');
    }
  }

  // DELETE: Remove Purchase Order from database
  async function handleDeleteOrder(orderId) {
    const confirmDelete = window.confirm(
      'Are you sure you want to delete this Purchase Order?'
    );

    if (!confirmDelete) {
      return;
    }

    try {
      const response = await fetch(
        `${API_URL}/${encodeURIComponent(orderId)}`,
        {
          method: 'DELETE',
        }
      );

      const result = await response.json();

      if (!response.ok) {
        throw new Error(
          result.detail || 'Unable to delete Purchase Order'
        );
      }

      alert('Purchase Order deleted successfully!');

      // Reload records from SQLite
      await fetchOrders();

    } catch (error) {
      console.error('Error deleting Purchase Order:', error);
      alert(error.message || 'Failed to delete Purchase Order');
    }
  }

  // Open the Edit Purchase Order form
  function handleEditOrder(order) {
    const monthNames = [
      'Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun',
      'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec',
    ];

    let formattedDate = order.date;

    if (!/^\d{4}-\d{2}-\d{2}$/.test(order.date)) {
      const [day, month, year] = order.date.split(' ');

      const monthNumber = String(
        monthNames.indexOf(month) + 1
      ).padStart(2, '0');

      formattedDate =
        `${year}-${monthNumber}-${day.padStart(2, '0')}`;
    }

    setFormData({
      id: order.id,
      supplier: order.supplier,
      date: formattedDate,
      amount: String(order.amount).replace(/[$,]/g, ''),
      status: order.status,
      notes: order.notes || '',
    });

    setEditingOrderId(order.id);
    setShowForm(true);
  }

  return (
    <section className="dashboard-content">

      <div className="page-heading">
        <div>
          <h1>Purchase Orders</h1>
          <p>Manage and monitor your supplier purchase orders.</p>
        </div>

        <button
          className="primary-button"
          onClick={handleCreateOrder}
        >
          + Create Purchase Order
        </button>
      </div>

      {showForm && (
        <section className="table-card purchase-form">

          <h2>
            {editingOrderId
              ? 'Edit Purchase Order'
              : 'Create Purchase Order'}
          </h2>

          <p>Enter the details of your purchase order.</p>

          <div className="form-grid">

            <div className="form-group">
              <label>PO Number</label>
              <input
                type="text"
                placeholder="e.g. PO-1005"
                value={formData.id}
                onChange={(event) =>
                  setFormData({
                    ...formData,
                    id: event.target.value,
                  })
                }
              />
            </div>

            <div className="form-group">
              <label>Supplier Name</label>
              <input
                type="text"
                placeholder="Enter supplier name"
                value={formData.supplier}
                onChange={(event) =>
                  setFormData({
                    ...formData,
                    supplier: event.target.value,
                  })
                }
              />
            </div>

            <div className="form-group">
              <label>Order Date</label>
              <input
                type="date"
                value={formData.date}
                onChange={(event) =>
                  setFormData({
                    ...formData,
                    date: event.target.value,
                  })
                }
              />
            </div>

            <div className="form-group">
              <label>Amount</label>
              <input
                type="number"
                min="0.01"
                step="0.01"
                placeholder="Enter amount"
                value={formData.amount}
                onChange={(event) =>
                  setFormData({
                    ...formData,
                    amount: event.target.value,
                  })
                }
              />
            </div>

            <div className="form-group">
              <label>Status</label>
              <select
                value={formData.status}
                onChange={(event) =>
                  setFormData({
                    ...formData,
                    status: event.target.value,
                  })
                }
              >
                <option value="Pending">Pending</option>
                <option value="Approved">Approved</option>
                <option value="Rejected">Rejected</option>
              </select>
            </div>

            <div className="form-group">
              <label>Notes</label>
              <textarea
                rows="3"
                placeholder="Enter additional purchase order notes"
                value={formData.notes}
                onChange={(event) =>
                  setFormData({
                    ...formData,
                    notes: event.target.value,
                  })
                }
              />
            </div>

          </div>

          <div className="form-actions">

            <button
              className="secondary-button"
              onClick={resetForm}
            >
              Cancel
            </button>

            <button
              className="primary-button"
              onClick={handleSaveOrder}
            >
              {editingOrderId
                ? 'Update Purchase Order'
                : 'Save Purchase Order'}
            </button>

          </div>
        </section>
      )}

      <section className="table-card">

        <div className="search-container">

          <input
            type="text"
            placeholder="Search by PO number or supplier..."
            value={searchTerm}
            onChange={(event) =>
              setSearchTerm(event.target.value)
            }
          />

          <select
            value={selectedStatus}
            onChange={(event) =>
              setSelectedStatus(event.target.value)
            }
          >
            <option value="All">All Statuses</option>
            <option value="Approved">Approved</option>
            <option value="Pending">Pending</option>
            <option value="Rejected">Rejected</option>
          </select>

        </div>

        <div className="section-header">
          <div>
            <h2>All Purchase Orders</h2>
            <p>Current purchase order records.</p>
          </div>
        </div>

        {loading && (
          <p>Loading purchase orders...</p>
        )}

        {loadError && (
          <p>{loadError}</p>
        )}

        {!loading && !loadError && (
          <div className="table-wrapper">

            <table>
              <thead>
                <tr>
                  <th>PO Number</th>
                  <th>Supplier</th>
                  <th>Order Date</th>
                  <th>Amount</th>
                  <th>Status</th>
                  <th>Notes</th>
                  <th>Actions</th>
                </tr>
              </thead>

              <tbody>

                {filteredOrders.map((po) => (
                  <tr key={po.id}>

                    <td className="shipment-id">{po.id}</td>
                    <td>{po.supplier}</td>
                    <td>{po.date}</td>
                    <td>{po.amount}</td>

                    <td>
                      <span
                        className={`status ${po.status.toLowerCase()}`}
                      >
                        {po.status}
                      </span>
                    </td>

                    <td>{po.notes || '—'}</td>

                    <td>
                      <button
                        type="button"
                        className="edit-button"
                        onClick={() => handleEditOrder(po)}
                      >
                        Edit
                      </button>

                      <button
                        type="button"
                        className="delete-button"
                        onClick={() => handleDeleteOrder(po.id)}
                      >
                        Delete
                      </button>
                    </td>

                  </tr>
                ))}

                {filteredOrders.length === 0 && (
                  <tr>
                    <td colSpan="7">
                      No Purchase Orders found.
                    </td>
                  </tr>
                )}

              </tbody>
            </table>

          </div>
        )}

      </section>

    </section>
  );
}

export default PurchaseOrders;
