import React, { useState } from 'react';
import { Routes, Route, Navigate } from 'react-router-dom';
import {
  AppBar,
  Toolbar,
  Typography,
  Container,
  Box,
  Alert,
  Snackbar
} from '@mui/material';
import UploadPage from './components/UploadPage';
import MappingPage from './components/MappingPage';
import ExtractionPage from './components/ExtractionPage';
import HistoryPage from './components/HistoryPage';
import Navigation from './components/Navigation';

// Demo token for development
const DEMO_TOKEN = 'demo-token-123';

function App() {
  const [token, setToken] = useState(DEMO_TOKEN);
  const [notification, setNotification] = useState({ open: false, message: '', severity: 'info' });

  const showNotification = (message, severity = 'info') => {
    setNotification({ open: true, message, severity });
  };

  const closeNotification = () => {
    setNotification({ ...notification, open: false });
  };

  return (
    <Box sx={{ flexGrow: 1 }}>
      <AppBar position="static">
        <Toolbar>
          <Typography variant="h6" component="div" sx={{ flexGrow: 1 }}>
            Commission Statement Extraction System
          </Typography>
          <Typography variant="body2">
            Demo Mode
          </Typography>
        </Toolbar>
      </AppBar>

      <Container maxWidth="lg" sx={{ mt: 4, mb: 4 }}>
        <Navigation />
        
        <Routes>
          <Route path="/" element={<Navigate to="/upload" replace />} />
          <Route 
            path="/upload" 
            element={<UploadPage token={token} showNotification={showNotification} />} 
          />
          <Route 
            path="/mapping/:extractionId" 
            element={<MappingPage token={token} showNotification={showNotification} />} 
          />
          <Route 
            path="/extraction/:extractionId" 
            element={<ExtractionPage token={token} showNotification={showNotification} />} 
          />
          <Route 
            path="/history" 
            element={<HistoryPage token={token} showNotification={showNotification} />} 
          />
        </Routes>
      </Container>

      <Snackbar
        open={notification.open}
        autoHideDuration={6000}
        onClose={closeNotification}
        anchorOrigin={{ vertical: 'bottom', horizontal: 'center' }}
      >
        <Alert 
          onClose={closeNotification} 
          severity={notification.severity}
          sx={{ width: '100%' }}
        >
          {notification.message}
        </Alert>
      </Snackbar>
    </Box>
  );
}

export default App;