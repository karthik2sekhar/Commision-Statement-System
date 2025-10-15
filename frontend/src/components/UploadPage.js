import React, { useState, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import { useDropzone } from 'react-dropzone';
import {
  Paper,
  Typography,
  Box,
  Button,
  CircularProgress,
  Card,
  CardContent,
  LinearProgress
} from '@mui/material';
import {
  CloudUpload,
  PictureAsPdf,
  CheckCircle
} from '@mui/icons-material';
import axios from 'axios';

function UploadPage({ token, showNotification }) {
  const [uploading, setUploading] = useState(false);
  const [uploadProgress, setUploadProgress] = useState(0);
  const navigate = useNavigate();

  const onDrop = useCallback(async (acceptedFiles) => {
    const file = acceptedFiles[0];
    if (!file) return;

    // Validate file type
    if (file.type !== 'application/pdf') {
      showNotification('Please upload a PDF file only', 'error');
      return;
    }

    // Validate file size (50MB max)
    const maxSize = 50 * 1024 * 1024;
    if (file.size > maxSize) {
      showNotification('File size must be less than 50MB', 'error');
      return;
    }

    setUploading(true);
    setUploadProgress(0);

    try {
      const formData = new FormData();
      formData.append('file', file);

      const response = await axios.post('/upload-statement', formData, {
        headers: {
          'Content-Type': 'multipart/form-data',
          'Authorization': `Bearer ${token}`
        },
        onUploadProgress: (progressEvent) => {
          const progress = Math.round((progressEvent.loaded * 100) / progressEvent.total);
          setUploadProgress(progress);
        }
      });

      const { extraction_id } = response.data;
      
      showNotification('File uploaded successfully! Processing...', 'success');
      
      // Navigate to mapping page
      setTimeout(() => {
        navigate(`/mapping/${extraction_id}`);
      }, 1000);

    } catch (error) {
      console.error('Upload error:', error);
      const message = error.response?.data?.detail || 'Upload failed. Please try again.';
      showNotification(message, 'error');
    } finally {
      setUploading(false);
      setUploadProgress(0);
    }
  }, [token, showNotification, navigate]);

  const { getRootProps, getInputProps, isDragActive, isDragReject } = useDropzone({
    onDrop,
    accept: {
      'application/pdf': ['.pdf']
    },
    maxFiles: 1,
    disabled: uploading
  });

  return (
    <Box>
      <Typography variant="h4" gutterBottom>
        Upload Commission Statement
      </Typography>
      
      <Typography variant="body1" color="text.secondary" paragraph>
        Upload a PDF commission statement to extract and map the data fields.
      </Typography>

      <Paper
        {...getRootProps()}
        sx={{
          p: 6,
          textAlign: 'center',
          border: '2px dashed',
          borderColor: isDragActive ? 'primary.main' : 'grey.300',
          backgroundColor: isDragActive ? 'action.hover' : 'background.paper',
          cursor: uploading ? 'not-allowed' : 'pointer',
          '&:hover': {
            borderColor: uploading ? 'grey.300' : 'primary.main',
            backgroundColor: uploading ? 'background.paper' : 'action.hover'
          }
        }}
      >
        <input {...getInputProps()} />
        
        {uploading ? (
          <Box>
            <CircularProgress size={60} sx={{ mb: 2 }} />
            <Typography variant="h6" gutterBottom>
              Uploading and Processing...
            </Typography>
            <Box sx={{ width: '100%', maxWidth: 400, mx: 'auto', mt: 2 }}>
              <LinearProgress 
                variant="determinate" 
                value={uploadProgress} 
                sx={{ height: 8, borderRadius: 4 }}
              />
              <Typography variant="body2" sx={{ mt: 1 }}>
                {uploadProgress}%
              </Typography>
            </Box>
          </Box>
        ) : (
          <Box>
            {isDragReject ? (
              <>
                <PictureAsPdf sx={{ fontSize: 60, color: 'error.main', mb: 2 }} />
                <Typography variant="h6" color="error.main" gutterBottom>
                  Invalid file type
                </Typography>
                <Typography variant="body2" color="text.secondary">
                  Only PDF files are accepted
                </Typography>
              </>
            ) : (
              <>
                <CloudUpload sx={{ fontSize: 60, color: 'primary.main', mb: 2 }} />
                <Typography variant="h6" gutterBottom>
                  {isDragActive ? 'Drop the PDF file here' : 'Drag & drop a PDF file here'}
                </Typography>
                <Typography variant="body2" color="text.secondary" paragraph>
                  or click to browse and select a file
                </Typography>
                <Button variant="outlined" component="span">
                  Choose File
                </Button>
              </>
            )}
          </Box>
        )}
      </Paper>

      {!uploading && (
        <Card sx={{ mt: 3 }}>
          <CardContent>
            <Typography variant="h6" gutterBottom>
              📋 File Requirements
            </Typography>
            <Typography variant="body2" component="ul" sx={{ pl: 2 }}>
              <li>File format: PDF only</li>
              <li>Maximum size: 50MB</li>
              <li>Content: Commission statements from insurance carriers</li>
              <li>Quality: Text should be readable (not scanned images)</li>
            </Typography>
          </CardContent>
        </Card>
      )}
    </Box>
  );
}

export default UploadPage;