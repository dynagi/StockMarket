import React, { useState, useEffect } from 'react';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogTrigger } from '@/components/ui/dialog';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table';
import { Badge } from '@/components/ui/badge';
import { getReceipts, createReceipt, validateReceipt, getProducts, getWarehouses } from '@/services/api';
import { Plus, TruckIcon, X, Check } from 'lucide-react';
import { toast } from 'sonner';

const Receipts = () => {
  const [receipts, setReceipts] = useState([]);
  const [products, setProducts] = useState([]);
  const [warehouses, setWarehouses] = useState([]);
  const [loading, setLoading] = useState(true);
  const [dialogOpen, setDialogOpen] = useState(false);
  const [formData, setFormData] = useState({
    supplier: '',
    warehouse_id: '',
    items: []
  });
  const [currentItem, setCurrentItem] = useState({
    product_id: '',
    quantity: 1
  });

  useEffect(() => {
    fetchData();
  }, []);

  const fetchData = async () => {
    try {
      const [receiptsData, productsData, warehousesData] = await Promise.all([
        getReceipts(),
        getProducts(),
        getWarehouses()
      ]);
      setReceipts(receiptsData);
      setProducts(productsData);
      setWarehouses(warehousesData);
    } catch (error) {
      toast.error('Failed to load receipts');
      console.error(error);
    } finally {
      setLoading(false);
    }
  };

  const addItem = () => {
    if (!currentItem.product_id || currentItem.quantity <= 0) {
      toast.error('Please select a product and enter valid quantity');
      return;
    }
    setFormData({
      ...formData,
      items: [...formData.items, { ...currentItem }]
    });
    setCurrentItem({ product_id: '', quantity: 1 });
  };

  const removeItem = (index) => {
    setFormData({
      ...formData,
      items: formData.items.filter((_, i) => i !== index)
    });
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (formData.items.length === 0) {
      toast.error('Please add at least one item');
      return;
    }
    try {
      await createReceipt(formData);
      toast.success('Receipt created successfully');
      setDialogOpen(false);
      setFormData({ supplier: '', warehouse_id: '', items: [] });
      fetchData();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to create receipt');
    }
  };

  const handleValidate = async (receiptId) => {
    try {
      await validateReceipt(receiptId);
      toast.success('Receipt validated! Stock levels updated.');
      fetchData();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to validate receipt');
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
      'waiting': 'bg-yellow-100 text-yellow-800',
      'ready': 'bg-blue-100 text-blue-800',
      'done': 'bg-green-100 text-green-800',
      'canceled': 'bg-red-100 text-red-800'
    };
    return colors[status] || colors['draft'];
  };

  return (
    <div className="space-y-6" data-testid="receipts-page">
      <div className="flex items-center justify-between">
        <h1 className="text-3xl font-bold text-gray-900">Receipts</h1>
        <Dialog open={dialogOpen} onOpenChange={setDialogOpen}>
          <DialogTrigger asChild>
            <Button data-testid="create-receipt-button">
              <Plus className="h-4 w-4 mr-2" />
              New Receipt
            </Button>
          </DialogTrigger>
          <DialogContent className="max-w-2xl max-h-[90vh] overflow-y-auto">
            <DialogHeader>
              <DialogTitle>Create New Receipt</DialogTitle>
            </DialogHeader>
            <form onSubmit={handleSubmit} className="space-y-4">
              <div className="space-y-2">
                <Label htmlFor="supplier">Supplier</Label>
                <Input
                  id="supplier"
                  value={formData.supplier}
                  onChange={(e) => setFormData({ ...formData, supplier: e.target.value })}
                  required
                  data-testid="receipt-supplier-input"
                />
              </div>
              <div className="space-y-2">
                <Label htmlFor="warehouse_id">Warehouse</Label>
                <select
                  id="warehouse_id"
                  className="w-full px-3 py-2 border rounded-md"
                  value={formData.warehouse_id}
                  onChange={(e) => setFormData({ ...formData, warehouse_id: e.target.value })}
                  required
                  data-testid="receipt-warehouse-select"
                >
                  <option value="">Select warehouse</option>
                  {warehouses.map(w => (
                    <option key={w.id} value={w.id}>{w.name}</option>
                  ))}
                </select>
              </div>

              {/* Add Items */}
              <div className="border-t pt-4">
                <Label className="mb-2 block">Add Items</Label>
                <div className="flex gap-2 mb-4">
                  <select
                    className="flex-1 px-3 py-2 border rounded-md"
                    value={currentItem.product_id}
                    onChange={(e) => setCurrentItem({ ...currentItem, product_id: e.target.value })}
                    data-testid="receipt-product-select"
                  >
                    <option value="">Select product</option>
                    {products.map(p => (
                      <option key={p.id} value={p.id}>{p.name} ({p.sku})</option>
                    ))}
                  </select>
                  <Input
                    type="number"
                    placeholder="Qty"
                    className="w-24"
                    value={currentItem.quantity}
                    onChange={(e) => setCurrentItem({ ...currentItem, quantity: parseInt(e.target.value) })}
                    min="1"
                    data-testid="receipt-quantity-input"
                  />
                  <Button type="button" onClick={addItem} data-testid="add-item-button">
                    <Plus className="h-4 w-4" />
                  </Button>
                </div>

                {/* Items List */}
                {formData.items.length > 0 && (
                  <div className="space-y-2">
                    {formData.items.map((item, index) => (
                      <div key={index} className="flex items-center justify-between p-2 bg-gray-50 rounded">
                        <span>{getProductName(item.product_id)} - {item.quantity} units</span>
                        <Button
                          type="button"
                          variant="ghost"
                          size="sm"
                          onClick={() => removeItem(index)}
                          data-testid={`remove-item-${index}`}
                        >
                          <X className="h-4 w-4" />
                        </Button>
                      </div>
                    ))}
                  </div>
                )}
              </div>

              <Button type="submit" className="w-full" data-testid="submit-receipt-button">
                Create Receipt
              </Button>
            </form>
          </DialogContent>
        </Dialog>
      </div>

      {/* Receipts Table */}
      <Card>
        <CardHeader>
          <CardTitle>All Receipts ({receipts.length})</CardTitle>
        </CardHeader>
        <CardContent>
          {loading ? (
            <div className="text-center py-8">Loading receipts...</div>
          ) : receipts.length === 0 ? (
            <div className="text-center py-8 text-gray-500">
              <TruckIcon className="h-12 w-12 mx-auto mb-4 text-gray-400" />
              <p>No receipts found</p>
            </div>
          ) : (
            <div className="overflow-x-auto">
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Reference</TableHead>
                    <TableHead>Supplier</TableHead>
                    <TableHead>Warehouse</TableHead>
                    <TableHead>Items</TableHead>
                    <TableHead>Status</TableHead>
                    <TableHead>Date</TableHead>
                    <TableHead>Actions</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {receipts.map((receipt) => (
                    <TableRow key={receipt.id} data-testid={`receipt-row-${receipt.reference}`}>
                      <TableCell className="font-medium">{receipt.reference}</TableCell>
                      <TableCell>{receipt.supplier}</TableCell>
                      <TableCell>{getWarehouseName(receipt.warehouse_id)}</TableCell>
                      <TableCell>{receipt.items.length} items</TableCell>
                      <TableCell>
                        <Badge className={getStatusColor(receipt.status)}>{receipt.status}</Badge>
                      </TableCell>
                      <TableCell>{new Date(receipt.created_at).toLocaleDateString()}</TableCell>
                      <TableCell>
                        {receipt.status !== 'done' && receipt.status !== 'canceled' && (
                          <Button
                            size="sm"
                            onClick={() => handleValidate(receipt.id)}
                            data-testid={`validate-receipt-${receipt.reference}`}
                          >
                            <Check className="h-4 w-4 mr-1" />
                            Validate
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

export default Receipts;
