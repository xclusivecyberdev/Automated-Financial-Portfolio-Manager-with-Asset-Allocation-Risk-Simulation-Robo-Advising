import React from 'react';
import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom';
import { ThemeProvider, createTheme, CssBaseline } from '@mui/material';
import { Provider } from 'react-redux';
import { store } from './store/store';

// Pages
import Dashboard from './pages/Dashboard';
import PortfolioOptimizer from './pages/PortfolioOptimizer';
import RiskAssessment from './pages/RiskAssessment';
import Analytics from './pages/Analytics';
import MonteCarloSimulation from './pages/MonteCarloSimulation';
import Rebalancing from './pages/Rebalancing';
import Login from './pages/Login';
import Layout from './components/Layout';

const theme = createTheme({
  palette: {
    mode: 'dark',
    primary: {
      main: '#1976d2',
    },
    secondary: {
      main: '#dc004e',
    },
    background: {
      default: '#0a1929',
      paper: '#1e1e1e',
    },
  },
  typography: {
    fontFamily: 'Roboto, sans-serif',
    h4: {
      fontWeight: 600,
    },
    h5: {
      fontWeight: 500,
    },
  },
});

function App() {
  return (
    <Provider store={store}>
      <ThemeProvider theme={theme}>
        <CssBaseline />
        <Router>
          <Routes>
            <Route path="/login" element={<Login />} />
            <Route path="/" element={<Layout />}>
              <Route index element={<Navigate to="/dashboard" replace />} />
              <Route path="dashboard" element={<Dashboard />} />
              <Route path="optimizer" element={<PortfolioOptimizer />} />
              <Route path="risk-assessment" element={<RiskAssessment />} />
              <Route path="analytics" element={<Analytics />} />
              <Route path="monte-carlo" element={<MonteCarloSimulation />} />
              <Route path="rebalancing" element={<Rebalancing />} />
            </Route>
          </Routes>
        </Router>
      </ThemeProvider>
    </Provider>
  );
}

export default App;
