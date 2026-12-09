
import { useState } from 'react';
import './App.css';

import Sidebar from './components/Sidebar';
import Dashboard from './pages/Dashboard';
import PurchaseOrders from './pages/PurchaseOrders';

function App() {
  const [activePage, setActivePage] = useState('overview');

  function renderPage() {
    switch (activePage) {
      case 'overview':
        return <Dashboard />;

      case 'purchase-orders':
        return <PurchaseOrders />;

      default:
        return (
          <section className="dashboard-content">
            <h1>Coming Soon</h1>
            <p>This module will be developed in a later lesson.</p>
          </section>
        );
    }
  }

  return (
    <div className="app-layout">
      <Sidebar
        activePage={activePage}
        onNavigate={setActivePage}
      />

      <main className="main-content">
        {renderPage()}
      </main>
    </div>
  );
}

export default App;
