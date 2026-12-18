function Sidebar({ activePage, onNavigate }) {
  const menuItems = [
    { id: 'overview', label: 'Overview', icon: '▦' },
    { id: 'purchase-orders', label: 'Purchase Orders', icon: '▤' },
    { id: 'data-mapping', label: 'Data Mapping', icon: '⇄' },
    { id: 'financial-analytics', label: 'Financial Analytics', icon: '◈' },
    { id: 'shipments', label: 'Shipments', icon: '⇢' },
    { id: 'inventory', label: 'Inventory', icon: '▣' },
    { id: 'cost-analysis', label: 'Cost Analysis', icon: '⌁' },
    { id: 'ai-assistant', label: 'AI Assistant', icon: '✧' },
    { id: 'reports', label: 'Reports', icon: '▧' },
  ];

  return (
    <aside className="sidebar">
      <div className="brand">
        <div className="brand-icon">S</div>
        <div>
          <h2>SupplyIQ</h2>
          <span>Intelligence Platform</span>
        </div>
      </div>
      <p className="nav-heading">WORKSPACE</p>
      <nav className="sidebar-nav" aria-label="Main navigation">
        {menuItems.map((item) => (
          <button
            key={item.id}
            type="button"
            className={`nav-item ${activePage === item.id ? 'active' : ''}`}
            onClick={() => onNavigate(item.id)}
            title={item.label}
          >
            <span aria-hidden="true">{item.icon}</span>
            {item.label}
          </button>
        ))}
      </nav>
      <div className="sidebar-bottom">
        <div className="user-avatar">SA</div>
        <div>
          <strong>Supply Admin</strong>
          <span>Administrator</span>
        </div>
      </div>
    </aside>
  );
}

export default Sidebar;
