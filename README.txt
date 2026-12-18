SUPPLYIQ FINANCIAL ANALYTICS FRONTEND UPDATE

Apply these five files to your existing frontend folder, preserving the folder structure:
- src/App.jsx
- src/components/Sidebar.jsx
- src/pages/FinancialAnalytics.jsx (new file)
- src/App.css
- src/index.css

No new npm packages are required. The charts use SVG.

The existing DataMapping.jsx, PurchaseOrders.jsx, Dashboard.jsx, main.jsx, package.json and package-lock.json are intentionally unchanged.

After copying the files:
1. Start the backend using your usual FastAPI command.
2. In a terminal, cd into the frontend folder.
3. Run: npm run dev
4. Open Financial Analytics from the sidebar.

The frontend reads GET http://127.0.0.1:8000/analytics/financial.
