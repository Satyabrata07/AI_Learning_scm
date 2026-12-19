
import { useState } from 'react';
import './App.css';

import DataMapping from './pages/DataMapping';
import Sidebar from './Components/Sidebar';
import Dashboard from './pages/Dashboard';
import PurchaseOrders from './pages/PurchaseOrders';
import FinancialAnalytics from './pages/FinancialAnalytics';
import Shipments from './pages/Shipments';
import Inventory from './pages/Inventory';
import CostAnalysis from './pages/CostAnalysis';
import AIAssistant from './pages/AIAssistant';

function App() {
  const [activePage, setActivePage] = useState('overview');

  function renderPage() {
    switch (activePage) {
      case 'overview':
        return <Dashboard key="overview" />;

      case 'purchase-orders':
        return <PurchaseOrders key="purchase-orders" />;

      case 'data-mapping':
        return <DataMapping key="data-mapping" />;

      case 'financial-analytics':
        return <FinancialAnalytics key="financial-analytics" />;

      case 'shipments':
        return <Shipments key="shipments" />;

      case 'inventory':
        return <Inventory key="inventory" />;
        case 'cost-analysis':
  return <CostAnalysis key="cost-analysis" />;
  case 'ai-assistant':
  return <AIAssistant key="ai-assistant" />;

      default:
        return (
          <section className="dashboard-content">
            <div className="page-heading">
              <div>
                <h1>Coming Soon</h1>
                <p>This module will be developed in a later lesson.</p>
              </div>
            </div>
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
