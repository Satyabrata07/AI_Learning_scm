import API_BASE_URL from '../config';
import { useEffect, useState } from 'react';

const API_URL = 'http://127.0.0.1:8000/mappings/';
const UPLOAD_URL = 'http://127.0.0.1:8000/mappings/upload';

function DataMapping() {
  const [mappings, setMappings] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [selectedFile, setSelectedFile] = useState(null);
  const [uploadMessage, setUploadMessage] = useState('');
  const [uploading, setUploading] = useState(false);

  async function loadMappings() {
    try {
      setLoading(true);
      setError('');

      const response = await fetch(API_URL);

      if (!response.ok) {
        throw new Error('Unable to load mappings.');
      }

      const data = await response.json();
      setMappings(data);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  async function handleUpload() {
    if (!selectedFile) {
      setUploadMessage('Please select an Excel file first.');
      return;
    }

    if (!selectedFile.name.toLowerCase().endsWith('.xlsx')) {
      setUploadMessage('Only .xlsx Excel files are supported.');
      return;
    }

    const formData = new FormData();
    formData.append('file', selectedFile);

    try {
      setUploading(true);
      setUploadMessage('');
      setError('');

      const response = await fetch(UPLOAD_URL, {
        method: 'POST',
        body: formData,
      });

      const result = await response.json();

      if (!response.ok) {
        throw new Error(result.detail || 'Upload failed.');
      }

      setUploadMessage(
        `Success! ${result.worksheets_processed} worksheets processed. ${result.mappings_saved} mappings saved.`
      );

      setSelectedFile(null);

      await loadMappings();
    } catch (err) {
      setUploadMessage(`Upload failed: ${err.message}`);
    } finally {
      setUploading(false);
    }
  }

  async function updateStatus(mapping, status) {
    try {
      setError('');

      const response = await fetch(`${API_URL}${mapping.id}`, {
        method: 'PATCH',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          source_column: mapping.source_column,
          target_column: mapping.target_column,
          source_sheet: mapping.source_sheet,
          target_sheet: mapping.target_sheet,
          confidence_score: mapping.confidence_score,
          confidence_level: mapping.confidence_level,
          status,
          reasons: mapping.reasons || [],
        }),
      });

      if (!response.ok) {
        const result = await response.json();
        throw new Error(result.detail || 'Unable to update mapping.');
      }

      await loadMappings();
    } catch (err) {
      setError(err.message);
    }
  }

  useEffect(() => {
    loadMappings();
  }, []);

  if (loading) {
    return (
      <div className="dashboard-content">
        Loading mappings...
      </div>
    );
  }

  return (
    <section className="dashboard-content">
      <h1>Data Mapping</h1>

      <p>
        Upload Excel files, review suggested column mappings,
        and approve or reject them.
      </p>

      {error && (
        <p style={{ color: 'red' }}>
          {error}
        </p>
      )}

      {/* Excel Upload Section */}
      <div style={uploadSectionStyle}>
        <h2>Upload Excel File</h2>

        <p>
          Select an Excel workbook to generate automatic
          column mapping suggestions.
        </p>

        <input
          type="file"
          accept=".xlsx"
          onChange={(event) => {
            setSelectedFile(event.target.files[0] || null);
            setUploadMessage('');
          }}
        />

        {selectedFile && (
          <p>
            Selected file: <strong>{selectedFile.name}</strong>
          </p>
        )}

        <button
          onClick={handleUpload}
          disabled={uploading}
          style={uploadButtonStyle}
        >
          {uploading ? 'Uploading...' : 'Upload and Generate Mappings'}
        </button>

        {uploadMessage && (
          <p style={{
            color: uploadMessage.startsWith('Success') ? 'green' : 'red',
            marginTop: '12px',
          }}>
            {uploadMessage}
          </p>
        )}
      </div>

      {/* Mapping Suggestions */}
      <div style={tableHeaderStyle}>
        <h2>Mapping Suggestions ({mappings.length})</h2>

        <button onClick={loadMappings}>
          Refresh
        </button>
      </div>

      {mappings.length === 0 ? (
        <p>No mappings found. Upload an Excel file to generate suggestions.</p>
      ) : (
        <div style={{ overflowX: 'auto' }}>
          <table style={tableStyle}>
            <thead>
              <tr>
                {[
                  'Source Column',
                  'Target Column',
                  'Confidence',
                  'Status',
                  'Actions',
                ].map((heading) => (
                  <th key={heading} style={headerCellStyle}>
                    {heading}
                  </th>
                ))}
              </tr>
            </thead>

            <tbody>
              {mappings.map((mapping) => (
                <tr key={mapping.id}>
                  <td style={cellStyle}>
                    <strong>{mapping.source_column}</strong>
                    <div>{mapping.source_sheet}</div>
                  </td>

                  <td style={cellStyle}>
                    {mapping.target_column || 'Unmapped'}
                    <div>{mapping.target_sheet}</div>
                  </td>

                  <td style={cellStyle}>
                    {Math.round(mapping.confidence_score * 100)}%
                    <div>{mapping.confidence_level}</div>
                  </td>

                  <td style={cellStyle}>
                    {mapping.status.toUpperCase()}
                  </td>

                  <td style={cellStyle}>
                    {mapping.status !== 'approved' && (
                      <button
                        onClick={() => updateStatus(mapping, 'approved')}
                      >
                        Approve
                      </button>
                    )}

                    {mapping.status !== 'rejected' && (
                      <button
                        style={{ marginLeft: '8px' }}
                        onClick={() => updateStatus(mapping, 'rejected')}
                      >
                        Reject
                      </button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}

const uploadSectionStyle = {
  background: 'white',
  padding: '24px',
  borderRadius: '10px',
  marginTop: '24px',
  marginBottom: '30px',
  border: '1px solid #e5e7eb',
};

const uploadButtonStyle = {
  marginLeft: '12px',
  padding: '10px 16px',
  cursor: 'pointer',
};

const tableHeaderStyle = {
  display: 'flex',
  justifyContent: 'space-between',
  alignItems: 'center',
  margin: '24px 0',
};

const tableStyle = {
  width: '100%',
  borderCollapse: 'collapse',
  background: 'white',
};

const headerCellStyle = {
  padding: '14px',
  textAlign: 'left',
  borderBottom: '1px solid #ddd',
};

const cellStyle = {
  padding: '14px',
  textAlign: 'left',
  borderBottom: '1px solid #eee',
};

export default DataMapping;
