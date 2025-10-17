import React, { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import {
  Paper,
  Typography,
  Box,
  Button,
  CircularProgress,
  Card,
  CardContent,
  Alert,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Chip
} from '@mui/material';
import {
  CheckCircle,
  Error as ErrorIcon,
  SaveAlt,
  History
} from '@mui/icons-material';
import axios from 'axios';

function ExtractionPage({ token, showNotification }) {
  const { extractionId } = useParams();
  const navigate = useNavigate();
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [extractionData, setExtractionData] = useState(null);
  const [validationData, setValidationData] = useState(null);

  useEffect(() => {
    extractData();
  }, [extractionId]);

  const extractData = async () => {
    try {
      setLoading(true);
      const response = await axios.get(`/extract-data/${extractionId}`, {
        headers: {
          'Authorization': `Bearer ${token}`
        }
      });

      const data = response.data;
      setExtractionData(data.extracted_data);
      setValidationData(data.extracted_data?.validation);

    } catch (error) {
      console.error('Extraction error:', error);
      const message = error.response?.data?.detail || 'Failed to extract data';
      showNotification(message, 'error');
    } finally {
      setLoading(false);
    }
  };

  const handleSaveToDatabase = async () => {
    if (!extractionData || !validationData?.is_valid) {
      showNotification('Cannot save invalid data to database', 'error');
      return;
    }

    setSaving(true);
    try {
      const response = await axios.post('/ingest-data', {
        extraction_id: extractionId,
        extracted_data: extractionData.extracted_values,  // First row (backward compatibility)
        extracted_rows: extractionData.extracted_rows,    // All rows (new feature)
        total_rows: extractionData.total_rows
      }, {
        headers: {
          'Authorization': `Bearer ${token}`,
          'Content-Type': 'application/json'
        }
      });

      const rowCount = extractionData.total_rows || 1;
      showNotification(`${rowCount} row(s) saved to database successfully!`, 'success');
      
      // Navigate to history page
      setTimeout(() => {
        navigate('/history');
      }, 2000);

    } catch (error) {
      console.error('Save error:', error);
      const message = error.response?.data?.detail || 'Failed to save data';
      showNotification(message, 'error');
    } finally {
      setSaving(false);
    }
  };

  const formatCurrency = (value) => {
    if (!value) return 'N/A';
    const numValue = parseFloat(value);
    return isNaN(numValue) ? value : `$${numValue.toFixed(2)}`;
  };

  const formatDate = (value) => {
    if (!value) return 'N/A';
    try {
      // Handle ISO date strings (YYYY-MM-DD) to avoid timezone issues
      if (typeof value === 'string' && value.match(/^\d{4}-\d{2}-\d{2}$/)) {
        const [year, month, day] = value.split('-');
        const date = new Date(parseInt(year), parseInt(month) - 1, parseInt(day));
        return date.toLocaleDateString();
      }
      // Handle other date formats
      const date = new Date(value);
      return date.toLocaleDateString();
    } catch {
      return value;
    }
  };

  if (loading) {
    return (
      <Box display="flex" justifyContent="center" alignItems="center" minHeight="400px">
        <CircularProgress size={60} />
        <Box ml={2}>
          <Typography variant="h6">
            Extracting data using saved field mappings...
          </Typography>
        </Box>
      </Box>
    );
  }

  return (
    <Box>
      <Typography variant="h4" gutterBottom>
        Data Extraction Results
      </Typography>
      
      <Typography variant="body1" color="text.secondary" paragraph>
        Review the extracted data below. If everything looks correct, save it to the database.
      </Typography>

      {/* Validation Status */}
      {validationData && (
        <Alert 
          severity={validationData.is_valid ? 'success' : 'error'} 
          sx={{ mb: 3 }}
          icon={validationData.is_valid ? <CheckCircle /> : <ErrorIcon />}
        >
          {validationData.is_valid 
            ? 'All required data extracted successfully!' 
            : 'Validation errors found. Please review the data below.'
          }
        </Alert>
      )}

      {/* Extracted Data Display - Multi-Row */}
      {extractionData && (
        <Card sx={{ mb: 3 }}>
          <CardContent>
            <Typography variant="h6" gutterBottom>
              Extracted Commission Statement Data
              {extractionData.total_rows && (
                <Chip 
                  label={`${extractionData.total_rows} rows extracted`} 
                  color="primary" 
                  size="small" 
                  sx={{ ml: 2 }} 
                />
              )}
            </Typography>
            
            <TableContainer component={Paper} variant="outlined">
              <Table>
                <TableHead>
                  <TableRow>
                    <TableCell><strong>Row #</strong></TableCell>
                    <TableCell><strong>Policy Number</strong></TableCell>
                    <TableCell><strong>Commission Amount</strong></TableCell>
                    <TableCell><strong>Statement Date</strong></TableCell>
                    <TableCell><strong>Status</strong></TableCell>
                  </TableRow>
                </TableHead>
                <TableBody>
                  {extractionData.extracted_rows && extractionData.extracted_rows.length > 0 ? (
                    extractionData.extracted_rows.map((row, index) => (
                      <TableRow key={index}>
                        <TableCell>{index + 1}</TableCell>
                        <TableCell>
                          <Typography variant="body1">
                            {row.policy_number || 'Not found'}
                          </Typography>
                        </TableCell>
                        <TableCell>
                          <Typography variant="body1" sx={{ fontWeight: 'bold', color: 'success.main' }}>
                            {formatCurrency(row.commission_amount)}
                          </Typography>
                        </TableCell>
                        <TableCell>
                          <Typography variant="body1">
                            {formatDate(row.statement_date)}
                          </Typography>
                        </TableCell>
                        <TableCell>
                          {row.policy_number && row.commission_amount && row.statement_date ? (
                            <Chip icon={<CheckCircle />} label="Complete" color="success" size="small" />
                          ) : (
                            <Chip icon={<ErrorIcon />} label="Incomplete" color="error" size="small" />
                          )}
                        </TableCell>
                      </TableRow>
                    ))
                  ) : (
                    <TableRow>
                      <TableCell colSpan={5}>
                        <Typography variant="body2" color="text.secondary" align="center">
                          No data extracted
                        </Typography>
                      </TableCell>
                    </TableRow>
                  )}
                </TableBody>
              </Table>
            </TableContainer>
          </CardContent>
        </Card>
      )}

      {/* Validation Details */}
      {validationData && (validationData.errors?.length > 0 || validationData.warnings?.length > 0) && (
        <Card sx={{ mb: 3 }}>
          <CardContent>
            <Typography variant="h6" gutterBottom>
              Validation Details
            </Typography>
            
            {validationData.errors?.length > 0 && (
              <Box sx={{ mb: 2 }}>
                <Typography variant="subtitle2" color="error" gutterBottom>
                  Errors:
                </Typography>
                {validationData.errors.map((error, index) => (
                  <Alert key={index} severity="error" sx={{ mb: 1 }}>
                    {error}
                  </Alert>
                ))}
              </Box>
            )}
            
            {validationData.warnings?.length > 0 && (
              <Box>
                <Typography variant="subtitle2" color="warning.main" gutterBottom>
                  Warnings:
                </Typography>
                {validationData.warnings.map((warning, index) => (
                  <Alert key={index} severity="warning" sx={{ mb: 1 }}>
                    {warning}
                  </Alert>
                ))}
              </Box>
            )}
          </CardContent>
        </Card>
      )}

      {/* Action Buttons */}
      <Box sx={{ display: 'flex', gap: 2 }}>
        <Button
          variant="contained"
          startIcon={<SaveAlt />}
          onClick={handleSaveToDatabase}
          disabled={!validationData?.is_valid || saving}
        >
          {saving ? <CircularProgress size={24} /> : 'Save to Database'}
        </Button>
        
        <Button
          variant="outlined"
          startIcon={<History />}
          onClick={() => navigate('/history')}
        >
          View All Extractions
        </Button>
      </Box>

      {/* Processing Info */}
      {extractionData && (
        <Card sx={{ mt: 3 }} variant="outlined">
          <CardContent>
            <Typography variant="caption" color="text.secondary">
              Extraction completed at: {new Date(extractionData.extraction_timestamp).toLocaleString()}
            </Typography>
          </CardContent>
        </Card>
      )}
    </Box>
  );
}

export default ExtractionPage;