import React, { useState, useEffect } from 'react';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogTrigger } from '@/components/ui/dialog';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table';
import { Badge } from '@/components/ui/badge';
import { getTransfers, createTransfer, completeTransfer, getProducts, getWarehouses } from '@/services/api';
import { Plus, ArrowRightLeft, Check } from 'lucide-react';
import { toast } from 'sonner';

const Transfers = () => {
  const [transfers, setTransfers] = useState([]);
  const [products, setProducts] = useState([]);
  const [warehouses, setWarehouses] = useState([]);
  const [loading, setLoading] = useState(true);
  const [dialogOpen, setDialogOpen] = useState(false);
  const [formData, setFormData] = useState({
    product_id: '',
    from_warehouse_id: '',
    to_warehouse_id: '',
    quantity: 1
  });

  useEffect(() => {
    fetchData();
  }, []);

  const fetchData = async () => {
    try {
      const [transfersData, productsData, warehousesData] = await Promise.all([
        getTransfers(),
        getProducts(),
        getWarehouses()
      ]);
      setTransfers(transfersData);
      setProducts(productsData);
      setWarehouses(warehousesData);
    } catch (error) {
      toast.error('Failed to load transfers');
      console.error(error);
    } finally {
      setLoading(false);
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (formData.from_warehouse_id === formData.to_warehouse_id) {
      toast.error('Source and destination warehouses must be different');
      return;
    }
    try {
      await createTransfer(formData);
      toast.success('Transfer created successfully');
      setDialogOpen(false);
      setFormData({
        product_id: '',
        from_warehouse_id: '',
        to_warehouse_id: '',
        quantity: 1
      });
      fetchData();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to create transfer');
    }
  };

  const handleComplete = async (transferId) => {
    try {
      await completeTransfer(transferId);
      toast.success('Transfer completed! Stock levels updated.');
      fetchData();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to complete transfer');
    }
  };

  const getProductName = (productId) => {
    const product = products.find(p => p.id === productId);
    return product ? product.name : 'Unknown';
  };

  const getWarehouseName = (warehouseId) => {
    const warehouse = warehouses.find(w => w.id === warehouseId);
    return warehouse ? warehouse.name : 'Unknown';
  };

  const getStatusColor = (status) => {
    const colors = {
      'draft': 'bg-gray-100 text-gray-800',
      'in_transit': 'bg-blue-100 text-blue-800',
      'done': 'bg-green-100 text-green-800',
      'canceled': 'bg-red-100 text-red-800'
    };
    return colors[status] || colors['draft'];
  };

  return (
    <div className="space-y-6" data-testid="transfers-page">
      <div className="flex items-center justify-between">
        <h1 className="text-3xl font-bold text-gray-900">Internal Transfers</h1>
        <Dialog open={dialogOpen} onOpenChange={setDialogOpen}>
          <DialogTrigger asChild>
            <Button data-testid="create-transfer-button">
              <Plus className="h-4 w-4 mr-2" />
              New Transfer
            </Button>
          </DialogTrigger>
          <DialogContent className="max-w-md">
            <DialogHeader>
              <DialogTitle>Create Internal Transfer</DialogTitle>
            </DialogHeader>
            <form onSubmit={handleSubmit} className="space-y-4">
              <div className="space-y-2">
                <Label htmlFor="product_id">Product</Label>
                <select
                  id="product_id"
                  className="w-full px-3 py-2 border rounded-md"
                  value={formData.product_id}
                  onChange={(e) => setFormData({ ...formData, product_id: e.target.value })}
                  required
                  data-testid="transfer-product-select"
                >
                  <option value="">Select product</option>
                  {products.map(p => (
                    <option key={p.id} value={p.id}>{p.name} ({p.sku})</option>
                  ))}
                </select>
              </div>
              <div className="space-y-2">
                <Label htmlFor="from_warehouse_id">From Warehouse</Label>
                <select
                  id="from_warehouse_id"
                  className="w-full px-3 py-2 border rounded-md"
                  value={formData.from_warehouse_id}
                  onChange={(e) => setFormData({ ...formData, from_warehouse_id: e.target.value })}
                  required
                  data-testid="transfer-from-warehouse-select"
                >
                  <option value="">Select warehouse</option>
                  {warehouses.map(w => (
                    <option key={w.id} value={w.id}>{w.name}</option>
                  ))}
                </select>
              </div>
              <div className="space-y-2">
                <Label htmlFor="to_warehouse_id">To Warehouse</Label>
                <select
                  id="to_warehouse_id"
                  className="w-full px-3 py-2 border rounded-md"
                  value={formData.to_warehouse_id}
                  onChange={(e) => setFormData({ ...formData, to_warehouse_id: e.target.value })}
                  required
                  data-testid="transfer-to-warehouse-select"
                >
                  <option value="">Select warehouse</option>
                  {warehouses.map(w => (
                    <option key={w.id} value={w.id}>{w.name}</option>
                  ))}
                </select>
              </div>
              <div className="space-y-2">
                <Label htmlFor="quantity">Quantity</Label>
                <Input
                  id="quantity"
                  type="number"
                  value={formData.quantity}
                  onChange={(e) => setFormData({ ...formData, quantity: parseInt(e.target.value) })}
                  required
                  min="1"
                  data-testid="transfer-quantity-input"
                />
              </div>
              <Button type="submit" className="w-full" data-testid="submit-transfer-button">
                Create Transfer
              </Button>
            </form>
          </DialogContent>
        </Dialog>
      </div>

      {/* Transfers Table */}
      <Card>
        <CardHeader>
          <CardTitle>All Transfers ({transfers.length})</CardTitle>
        </CardHeader>
        <CardContent>
          {loading ? (
            <div className="text-center py-8">Loading transfers...</div>
          ) : transfers.length === 0 ? (
            <div className="text-center py-8 text-gray-500">
              <ArrowRightLeft className="h-12 w-12 mx-auto mb-4 text-gray-400" />
              <p>No transfers found</p>
            </div>
          ) : (
            <div className="overflow-x-auto">
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Reference</TableHead>
                    <TableHead>Product</TableHead>
                    <TableHead>From</TableHead>
                    <TableHead>To</TableHead>
                    <TableHead>Quantity</TableHead>
                    <TableHead>Status</TableHead>
                    <TableHead>Date</TableHead>
                    <TableHead>Actions</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {transfers.map((transfer) => (
                    <TableRow key={transfer.id} data-testid={`transfer-row-${transfer.reference}`}>
                      <TableCell className="font-medium">{transfer.reference}</TableCell>
                      <TableCell>{getProductName(transfer.product_id)}</TableCell>
                      <TableCell>{getWarehouseName(transfer.from_warehouse_id)}</TableCell>
                      <TableCell>{getWarehouseName(transfer.to_warehouse_id)}</TableCell>
                      <TableCell>{transfer.quantity}</TableCell>
                      <TableCell>
                        <Badge className={getStatusColor(transfer.status)}>{transfer.status}</Badge>
                      </TableCell>
                      <TableCell>{new Date(transfer.created_at).toLocaleDateString()}</TableCell>
                      <TableCell>
                        {transfer.status !== 'done' && transfer.status !== 'canceled' && (
                          <Button
                            size="sm"
                            onClick={() => handleComplete(transfer.id)}
                            data-testid={`complete-transfer-${transfer.reference}`}
                          >
                            <Check className="h-4 w-4 mr-1" />
                            Complete
                          </Button>
                        )}
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
};

export default Transfers;
