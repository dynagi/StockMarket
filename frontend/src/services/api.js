import axios from 'axios';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

const getAuthHeader = () => {
  const token = localStorage.getItem('token');
  return token ? { Authorization: `Bearer ${token}` } : {};
};

// Warehouses
export const getWarehouses = async () => {
  const response = await axios.get(`${API}/warehouses`, {
    headers: getAuthHeader()
  });
  return response.data;
};

export const createWarehouse = async (data) => {
  const response = await axios.post(`${API}/warehouses`, data, {
    headers: getAuthHeader()
  });
  return response.data;
};

export const updateWarehouse = async (id, data) => {
  const response = await axios.put(`${API}/warehouses/${id}`, data, {
    headers: getAuthHeader()
  });
  return response.data;
};

export const deleteWarehouse = async (id) => {
  const response = await axios.delete(`${API}/warehouses/${id}`, {
    headers: getAuthHeader()
  });
  return response.data;
};

// Products
export const getProducts = async () => {
  const response = await axios.get(`${API}/products`, {
    headers: getAuthHeader()
  });
  return response.data;
};

export const createProduct = async (data) => {
  const response = await axios.post(`${API}/products`, data, {
    headers: getAuthHeader()
  });
  return response.data;
};

export const updateProduct = async (id, data) => {
  const response = await axios.put(`${API}/products/${id}`, data, {
    headers: getAuthHeader()
  });
  return response.data;
};

export const deleteProduct = async (id) => {
  const response = await axios.delete(`${API}/products/${id}`, {
    headers: getAuthHeader()
  });
  return response.data;
};

export const getProductStock = async (id) => {
  const response = await axios.get(`${API}/products/${id}/stock`, {
    headers: getAuthHeader()
  });
  return response.data;
};

// Receipts
export const getReceipts = async (status = null) => {
  const url = status ? `${API}/receipts?status=${status}` : `${API}/receipts`;
  const response = await axios.get(url, {
    headers: getAuthHeader()
  });
  return response.data;
};

export const createReceipt = async (data) => {
  const response = await axios.post(`${API}/receipts`, data, {
    headers: getAuthHeader()
  });
  return response.data;
};

export const validateReceipt = async (id) => {
  const response = await axios.post(`${API}/receipts/${id}/validate`, {}, {
    headers: getAuthHeader()
  });
  return response.data;
};

export const updateReceiptStatus = async (id, status) => {
  const response = await axios.put(`${API}/receipts/${id}/status?status=${status}`, {}, {
    headers: getAuthHeader()
  });
  return response.data;
};

// Deliveries
export const getDeliveries = async (status = null) => {
  const url = status ? `${API}/deliveries?status=${status}` : `${API}/deliveries`;
  const response = await axios.get(url, {
    headers: getAuthHeader()
  });
  return response.data;
};

export const createDelivery = async (data) => {
  const response = await axios.post(`${API}/deliveries`, data, {
    headers: getAuthHeader()
  });
  return response.data;
};

export const validateDelivery = async (id) => {
  const response = await axios.post(`${API}/deliveries/${id}/validate`, {}, {
    headers: getAuthHeader()
  });
  return response.data;
};

export const updateDeliveryStatus = async (id, status) => {
  const response = await axios.put(`${API}/deliveries/${id}/status?status=${status}`, {}, {
    headers: getAuthHeader()
  });
  return response.data;
};

// Adjustments
export const getAdjustments = async () => {
  const response = await axios.get(`${API}/adjustments`, {
    headers: getAuthHeader()
  });
  return response.data;
};

export const createAdjustment = async (data) => {
  const response = await axios.post(`${API}/adjustments`, data, {
    headers: getAuthHeader()
  });
  return response.data;
};

// Transfers
export const getTransfers = async (status = null) => {
  const url = status ? `${API}/transfers?status=${status}` : `${API}/transfers`;
  const response = await axios.get(url, {
    headers: getAuthHeader()
  });
  return response.data;
};

export const createTransfer = async (data) => {
  const response = await axios.post(`${API}/transfers`, data, {
    headers: getAuthHeader()
  });
  return response.data;
};

export const completeTransfer = async (id) => {
  const response = await axios.post(`${API}/transfers/${id}/complete`, {}, {
    headers: getAuthHeader()
  });
  return response.data;
};

// Move History
export const getMoveHistory = async (filters = {}) => {
  const params = new URLSearchParams();
  if (filters.product_id) params.append('product_id', filters.product_id);
  if (filters.warehouse_id) params.append('warehouse_id', filters.warehouse_id);
  if (filters.move_type) params.append('move_type', filters.move_type);
  
  const url = `${API}/move-history${params.toString() ? '?' + params.toString() : ''}`;
  const response = await axios.get(url, {
    headers: getAuthHeader()
  });
  return response.data;
};

// Dashboard
export const getDashboardKPIs = async () => {
  const response = await axios.get(`${API}/dashboard/kpis`, {
    headers: getAuthHeader()
  });
  return response.data;
};

export const getRecentActivity = async (limit = 10) => {
  const response = await axios.get(`${API}/dashboard/recent-activity?limit=${limit}`, {
    headers: getAuthHeader()
  });
  return response.data;
};

// Password Reset
export const requestPasswordReset = async (email) => {
  const response = await axios.post(`${API}/auth/password-reset/request`, { email });
  return response.data;
};

export const verifyPasswordReset = async (email, otp, new_password) => {
  const response = await axios.post(`${API}/auth/password-reset/verify`, {
    email,
    otp,
    new_password
  });
  return response.data;
};
