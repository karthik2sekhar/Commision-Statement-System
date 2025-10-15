import React, { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import {
  Paper,
  Typography,
  Box,
  Button,
  CircularProgress,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Select,
  MenuItem,
  FormControl,
  Chip,
  Alert,
  Card,
  CardContent
} from '@mui/material';
import {
  CheckCircle,
  Warning,
  Error as ErrorIcon,
  NavigateNext
} from '@mui/icons-material';
import axios from 'axios';

function MappingPage({ token, showNotification }) {
  const { extractionId } = useParams();
  const navigate = useNavigate();
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [mappingData, setMappingData] = useState(null);
  const [selectedMappings, setSelectedMappings] = useState({});
  const [availableFields, setAvailableFields] = useState([]);

  // Required database fields
  const requiredFields = [
    { id: 'policy_number', label: 'Policy Number', description: 'Insurance policy number or ID' },
    { id: 'commission_amount', label: 'Commission Amount', description: 'Monetary commission value' },
    { id: 'statement_date', label: 'Statement Date', description: 'Date of the commission statement' }
  ];

  useEffect(() => {
    loadMappingSuggestions();
  }, [extractionId]);

  const loadMappingSuggestions = async () => {
    try {
      setLoading(true);
      const response = await axios.get(`/suggest-mappings/${extractionId}`, {
        headers: {
          'Authorization': `Bearer ${token}`
        }
      });

      const data = response.data;
      setMappingData(data);

      // Handle existing mapping case
      if (data.status === 'existing_mapping_found') {
        showNotification('Existing mapping found for this carrier!', 'info');
        setTimeout(() => {
          navigate(`/extraction/${extractionId}`);
        }, 2000);
        return;
      }

      // Process suggested mappings
      if (data.suggested_mappings && data.suggested_mappings.mappings) {
        const suggestions = {};
        data.suggested_mappings.mappings.forEach(mapping => {
          suggestions[mapping.db_field] = mapping.source_field;
        });
        setSelectedMappings(suggestions);
        
        // Extract available fields
        if (data.suggested_mappings.available_fields) {
          setAvailableFields(['-- Select Field --', ...data.suggested_mappings.available_fields]);
        }
      }

    } catch (error) {
      console.error('Mapping error:', error);
      const message = error.response?.data?.detail || 'Failed to load mapping suggestions';
      showNotification(message, 'error');
    } finally {
      setLoading(false);
    }
  };

  const handleMappingChange = (fieldId, selectedField) => {
    setSelectedMappings(prev => ({
      ...prev,
      [fieldId]: selectedField === '-- Select Field --' ? '' : selectedField
    }));
  };

  const getConfidenceColor = (confidence) => {
    switch (confidence) {
      case 'high': return 'success';
      case 'medium': return 'warning';
      case 'low': return 'error';
      default: return 'default';
    }
  };

  const getConfidenceIcon = (confidence) => {
    switch (confidence) {
      case 'high': return <CheckCircle />;
      case 'medium': return <Warning />;
      case 'low': return <ErrorIcon />;
      default: return null;
    }
  };

  const isFormValid = () => {
    return requiredFields.every(field => 
      selectedMappings[field.id] && selectedMappings[field.id] !== ''
    );
  };

  const handleConfirmMappings = async () => {
    if (!isFormValid()) {
      showNotification('Please map all required fields', 'error');
      return;
    }

    setSaving(true);
    try {
      // Convert selected mappings to the format expected by the backend
      const mappingsToSave = {
        extraction_id: extractionId,
        carrier_id: mappingData.carrier_id,
        mappings: {
          mappings: requiredFields.map(field => ({
            db_field: field.id,
            source_field: selectedMappings[field.id],
            extraction_path: `auto_detected_${field.id}`, // This would be improved with actual path detection
            extraction_method: field.id === 'commission_amount' ? 'currency' : 
                              field.id === 'statement_date' ? 'date_parse' : 'direct',
            confidence: 'user_confirmed'
          }))
        }
      };

      await axios.post('/confirm-mappings', mappingsToSave, {
        headers: {
          'Authorization': `Bearer ${token}`,
          'Content-Type': 'application/json'
        }
      });

      showNotification('Field mappings saved successfully!', 'success');
      
      // Navigate to extraction page
      setTimeout(() => {
        navigate(`/extraction/${extractionId}`);
      }, 1000);

    } catch (error) {
      console.error('Save error:', error);
      const message = error.response?.data?.detail || 'Failed to save mappings';
      showNotification(message, 'error');
    } finally {
      setSaving(false);
    }
  };

  if (loading) {
    return (
      <Box display="flex" justifyContent="center" alignItems="center" minHeight="400px">
        <CircularProgress size={60} />
        <Box ml={2}>
          <Typography variant="h6">
            Analyzing document and generating field mappings...
          </Typography>
        </Box>
      </Box>
    );
  }

  return (
    <Box>
      <Typography variant="h4" gutterBottom>
        Field Mapping Configuration
      </Typography>
      
      <Typography variant="body1" color="text.secondary" paragraph>
        Map the extracted fields from your document to the required database fields.
        This mapping will be saved and reused for future documents from the same carrier.
      </Typography>

      {mappingData && (
        <Card sx={{ mb: 3 }}>
          <CardContent>
            <Typography variant="h6" gutterBottom>
              Document Analysis
            </Typography>
            <Typography variant="body2">
              <strong>Carrier:</strong> {mappingData.carrier_id}
            </Typography>
            <Typography variant="body2">
              <strong>Available Fields:</strong> {availableFields.length - 1} detected
            </Typography>
          </CardContent>
        </Card>
      )}

      <TableContainer component={Paper}>
        <Table>
          <TableHead>
            <TableRow>
              <TableCell><strong>Database Field</strong></TableCell>
              <TableCell><strong>Description</strong></TableCell>
              <TableCell><strong>Extracted Field</strong></TableCell>
              <TableCell><strong>Confidence</strong></TableCell>
            </TableRow>
          </TableHead>
          <TableBody>
            {requiredFields.map((field) => {
              const suggestedMapping = mappingData?.suggested_mappings?.mappings?.find(
                m => m.db_field === field.id
              );
              const confidence = suggestedMapping?.confidence || 'low';

              return (
                <TableRow key={field.id}>
                  <TableCell>
                    <Typography variant="subtitle2">
                      {field.label}
                    </Typography>
                  </TableCell>
                  <TableCell>
                    <Typography variant="body2" color="text.secondary">
                      {field.description}
                    </Typography>
                  </TableCell>
                  <TableCell>
                    <FormControl fullWidth size="small">
                      <Select
                        value={selectedMappings[field.id] || ''}
                        onChange={(e) => handleMappingChange(field.id, e.target.value)}
                        displayEmpty
                      >
                        {availableFields.map((fieldOption) => (
                          <MenuItem key={fieldOption} value={fieldOption}>
                            {fieldOption}
                          </MenuItem>
                        ))}
                      </Select>
                    </FormControl>
                  </TableCell>
                  <TableCell>
                    <Chip
                      icon={getConfidenceIcon(confidence)}
                      label={confidence.toUpperCase()}
                      color={getConfidenceColor(confidence)}
                      size="small"
                    />
                  </TableCell>
                </TableRow>
              );
            })}
          </TableBody>
        </Table>
      </TableContainer>

      {!isFormValid() && (
        <Alert severity="warning" sx={{ mt: 2 }}>
          Please map all required fields before proceeding.
        </Alert>
      )}

      <Box sx={{ mt: 3, display: 'flex', gap: 2 }}>
        <Button
          variant="contained"
          endIcon={<NavigateNext />}
          onClick={handleConfirmMappings}
          disabled={!isFormValid() || saving}
        >
          {saving ? <CircularProgress size={24} /> : 'Confirm Mappings & Extract Data'}
        </Button>
      </Box>
    </Box>
  );
}

export default MappingPage;