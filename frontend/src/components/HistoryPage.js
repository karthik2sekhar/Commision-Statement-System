import React, { useState, useEffect } from 'react';
import {
  Paper,
  Typography,
  Box,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Chip,
  Button,
  Card,
  CardContent,
  Grid,
  CircularProgress
} from '@mui/material';
import {
  Refresh,
  FilePresent,
  CheckCircle,
  Error as ErrorIcon,
  Schedule
} from '@mui/icons-material';
import axios from 'axios';

function HistoryPage({ token, showNotification }) {
  const [loading, setLoading] = useState(true);
  const [extractions, setExtractions] = useState([]);
  const [carriers, setCarriers] = useState([]);

  useEffect(() => {
    loadData();
  }, []);

  const loadData = async () => {
    try {
      setLoading(true);
      
      // Load extractions and carriers in parallel
      const [extractionsResponse, carriersResponse] = await Promise.all([
        axios.get('/extractions', {
          headers: { 'Authorization': `Bearer ${token}` }
        }),
        axios.get('/carriers', {
          headers: { 'Authorization': `Bearer ${token}` }
        })
      ]);

      setExtractions(extractionsResponse.data.extractions || []);
      setCarriers(carriersResponse.data.carriers || []);

    } catch (error) {
      console.error('Load error:', error);
      const message = error.response?.data?.detail || 'Failed to load data';
      showNotification(message, 'error');
    } finally {
      setLoading(false);
    }
  };

  const getStatusChip = (status) => {
    const statusConfig = {
      'processed': { color: 'success', icon: <CheckCircle /> },
      'processing': { color: 'warning', icon: <Schedule /> },
      'error': { color: 'error', icon: <ErrorIcon /> }
    };

    const config = statusConfig[status] || statusConfig['processing'];
    
    return (
      <Chip
        icon={config.icon}
        label={status.toUpperCase()}
        color={config.color}
        size="small"
      />
    );
  };

  const formatDate = (dateString) => {
    try {
      return new Date(dateString).toLocaleString();
    } catch {
      return 'Invalid date';
    }
  };

  if (loading) {
    return (
      <Box display="flex" justifyContent="center" alignItems="center" minHeight="400px">
        <CircularProgress size={60} />
        <Box ml={2}>
          <Typography variant="h6">
            Loading extraction history...
          </Typography>
        </Box>
      </Box>
    );
  }

  return (
    <Box>
      <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 3 }}>
        <Typography variant="h4">
          Extraction History
        </Typography>
        <Button
          startIcon={<Refresh />}
          onClick={loadData}
          variant="outlined"
        >
          Refresh
        </Button>
      </Box>

      {/* Summary Cards */}
      <Grid container spacing={3} sx={{ mb: 4 }}>
        <Grid item xs={12} sm={6} md={3}>
          <Card>
            <CardContent>
              <Typography color="textSecondary" gutterBottom variant="body2">
                Total Extractions
              </Typography>
              <Typography variant="h4">
                {extractions.length}
              </Typography>
            </CardContent>
          </Card>
        </Grid>
        
        <Grid item xs={12} sm={6} md={3}>
          <Card>
            <CardContent>
              <Typography color="textSecondary" gutterBottom variant="body2">
                Successful Extractions
              </Typography>
              <Typography variant="h4" color="success.main">
                {extractions.filter(e => e.status === 'processed').length}
              </Typography>
            </CardContent>
          </Card>
        </Grid>
        
        <Grid item xs={12} sm={6} md={3}>
          <Card>
            <CardContent>
              <Typography color="textSecondary" gutterBottom variant="body2">
                Configured Carriers
              </Typography>
              <Typography variant="h4">
                {carriers.length}
              </Typography>
            </CardContent>
          </Card>
        </Grid>
        
        <Grid item xs={12} sm={6} md={3}>
          <Card>
            <CardContent>
              <Typography color="textSecondary" gutterBottom variant="body2">
                Commission Records
              </Typography>
              <Typography variant="h4">
                {extractions.reduce((total, e) => total + (e.commission_statements_count || 0), 0)}
              </Typography>
            </CardContent>
          </Card>
        </Grid>
      </Grid>

      {/* Extractions Table */}
      <Paper sx={{ mb: 4 }}>
        <Box sx={{ p: 2 }}>
          <Typography variant="h6" gutterBottom>
            Recent Extractions
          </Typography>
        </Box>
        
        <TableContainer>
          <Table>
            <TableHead>
              <TableRow>
                <TableCell>Filename</TableCell>
                <TableCell>Status</TableCell>
                <TableCell>Processed Date</TableCell>
                <TableCell>Commission Records</TableCell>
                <TableCell>Extraction ID</TableCell>
              </TableRow>
            </TableHead>
            <TableBody>
              {extractions.length === 0 ? (
                <TableRow>
                  <TableCell colSpan={5} align="center" sx={{ py: 4 }}>
                    <FilePresent sx={{ fontSize: 48, color: 'text.secondary', mb: 2 }} />
                    <Typography variant="h6" color="text.secondary">
                      No extractions found
                    </Typography>
                    <Typography variant="body2" color="text.secondary">
                      Upload your first commission statement to get started.
                    </Typography>
                  </TableCell>
                </TableRow>
              ) : (
                extractions.map((extraction) => (
                  <TableRow key={extraction.id} hover>
                    <TableCell>
                      <Typography variant="body2" sx={{ fontWeight: 'medium' }}>
                        {extraction.filename}
                      </Typography>
                    </TableCell>
                    <TableCell>
                      {getStatusChip(extraction.status)}
                    </TableCell>
                    <TableCell>
                      <Typography variant="body2">
                        {formatDate(extraction.created_at)}
                      </Typography>
                    </TableCell>
                    <TableCell>
                      <Typography variant="body2">
                        {extraction.commission_statements_count || 0}
                      </Typography>
                    </TableCell>
                    <TableCell>
                      <Typography variant="body2" sx={{ fontFamily: 'monospace', fontSize: '0.875rem' }}>
                        {extraction.id.slice(0, 8)}...
                      </Typography>
                    </TableCell>
                  </TableRow>
                ))
              )}
            </TableBody>
          </Table>
        </TableContainer>
      </Paper>

      {/* Carriers Table */}
      <Paper>
        <Box sx={{ p: 2 }}>
          <Typography variant="h6" gutterBottom>
            Configured Carriers
          </Typography>
        </Box>
        
        <TableContainer>
          <Table>
            <TableHead>
              <TableRow>
                <TableCell>Carrier ID</TableCell>
                <TableCell>Carrier Name</TableCell>
                <TableCell>Field Mappings</TableCell>
                <TableCell>Created Date</TableCell>
              </TableRow>
            </TableHead>
            <TableBody>
              {carriers.length === 0 ? (
                <TableRow>
                  <TableCell colSpan={4} align="center" sx={{ py: 4 }}>
                    <Typography variant="body2" color="text.secondary">
                      No carrier mappings configured yet.
                    </Typography>
                  </TableCell>
                </TableRow>
              ) : (
                carriers.map((carrier) => (
                  <TableRow key={carrier.id} hover>
                    <TableCell>
                      <Typography variant="body2" sx={{ fontWeight: 'medium' }}>
                        {carrier.carrier_id}
                      </Typography>
                    </TableCell>
                    <TableCell>
                      <Typography variant="body2">
                        {carrier.carrier_name || 'N/A'}
                      </Typography>
                    </TableCell>
                    <TableCell>
                      <Chip
                        label={`${carrier.mappings_count || 0} fields`}
                        size="small"
                        variant="outlined"
                      />
                    </TableCell>
                    <TableCell>
                      <Typography variant="body2">
                        {formatDate(carrier.created_at)}
                      </Typography>
                    </TableCell>
                  </TableRow>
                ))
              )}
            </TableBody>
          </Table>
        </TableContainer>
      </Paper>
    </Box>
  );
}

export default HistoryPage;