import React from 'react';
import { useLocation, Link as RouterLink } from 'react-router-dom';
import { 
  Paper, 
  Tabs, 
  Tab, 
  Box 
} from '@mui/material';
import {
  CloudUpload,
  Mapping,
  DataUsage,
  History
} from '@mui/icons-material';

function Navigation() {
  const location = useLocation();

  const getTabValue = (pathname) => {
    if (pathname.startsWith('/upload')) return 0;
    if (pathname.startsWith('/mapping')) return 1;
    if (pathname.startsWith('/extraction')) return 2;
    if (pathname.startsWith('/history')) return 3;
    return 0;
  };

  const currentTab = getTabValue(location.pathname);

  return (
    <Paper sx={{ mb: 3 }}>
      <Box sx={{ borderBottom: 1, borderColor: 'divider' }}>
        <Tabs value={currentTab} variant="fullWidth">
          <Tab
            icon={<CloudUpload />}
            label="Upload PDF"
            component={RouterLink}
            to="/upload"
            sx={{ textTransform: 'none' }}
          />
          <Tab
            icon={<Mapping />}
            label="Field Mapping"
            disabled
            sx={{ textTransform: 'none' }}
          />
          <Tab
            icon={<DataUsage />}
            label="Data Extraction"
            disabled
            sx={{ textTransform: 'none' }}
          />
          <Tab
            icon={<History />}
            label="History"
            component={RouterLink}
            to="/history"
            sx={{ textTransform: 'none' }}
          />
        </Tabs>
      </Box>
    </Paper>
  );
}

export default Navigation;