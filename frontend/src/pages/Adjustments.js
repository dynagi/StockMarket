import React, { useState, useEffect } from 'react';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Textarea } from '@/components/ui/textarea';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogTrigger } from '@/components/ui/dialog';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table';
import { Badge } from '@/components/ui/badge';
import { getAdjustments, createAdjustment, getProducts, getWarehouses } from '@/services/api';
import { Plus, ArrowRightLeft } from 'lucide-react';
import { toast } from 'sonner';

const Adjustments = () => {
  const [adjustments, setAdjustments] = useState([]);
  const [products, setProducts] = useState([]);
  const [warehouses, setWarehouses] = useState([]);
  const [loading, setLoading] = useState(true);
  const [dialogOpen, setDialogOpen] = useState(false);
  const [formData, setFormData] = useState({
    product_id: '',
    warehouse_id: '',
    counted_quantity: 0,
    reason: ''
  });

  useEffect(() => {
    fetchData();
  }, []);

  const fetchData = async () => {
    try {
      const [adjustmentsData, productsData, warehousesData] = await Promise.all([
        getAdjustments(),
        getProducts(),
        getWarehouses()
      ]);
      setAdjustments(adjustmentsData);
      setProducts(productsData);
      setWarehouses(warehousesData);
    } catch (error) {
      toast.error('Failed to load adjustments');
      console.error(error);
    } finally {
      setLoading(false);
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    try {
      await createAdjustment(formData);
      toast.success('Inventory adjustment created successfully');
      setDialogOpen(false);
      setFormData({
        product_id: '',
        warehouse_id: '',
        counted_quantity: 0,
        reason: ''
      });
      fetchData();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to create adjustment');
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

  return (
    <div className="space-y-6" data-testid="adjustments-page">
      <div className="flex items-center justify-between">
        <h1 className="text-3xl font-bold text-gray-900">Inventory Adjustments</h1>
        <Dialog open={dialogOpen} onOpenChange={setDialogOpen}>
          <DialogTrigger asChild>
            <Button data-testid="create-adjustment-button">
              <Plus className="h-4 w-4 mr-2" />
              New Adjustment
            </Button>
          </DialogTrigger>
          <DialogContent className="max-w-md">
            <DialogHeader>
              <DialogTitle>Create Inventory Adjustment</DialogTitle>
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
                  data-testid="adjustment-product-select"
                >
                  <option value="">Select product</option>
                  {products.map(p => (
                    <option key={p.id} value={p.id}>{p.name} ({p.sku})</option>
                  ))}
                </select>
              </div>
              <div className="space-y-2">
                <Label htmlFor="warehouse_id">Warehouse</Label>
                <select
                  id="warehouse_id"
                  className="w-full px-3 py-2 border rounded-md"
                  value={formData.warehouse_id}
                  onChange={(e) => setFormData({ ...formData, warehouse_id: e.target.value })}
                  required
                  data-testid="adjustment-warehouse-select"
                >
                  <option value="">Select warehouse</option>
                  {warehouses.map(w => (
                    <option key={w.id} value={w.id}>{w.name}</option>
                  ))}
                </select>
              </div>
              <div className="space-y-2">
                <Label htmlFor="counted_quantity">Counted Quantity</Label>
                <Input
                  id="counted_quantity"
                  type="number"
                  value={formData.counted_quantity}
                  onChange={(e) => setFormData({ ...formData, counted_quantity: parseInt(e.target.value) })}
                  required
                  min="0"
                  data-testid="adjustment-quantity-input"
                />
              </div>
              <div className="space-y-2">
                <Label htmlFor="reason">Reason (Optional)</Label>
                <Textarea
                  id="reason"
                  value={formData.reason}
                  onChange={(e) => setFormData({ ...formData, reason: e.target.value })}
                  placeholder="Explain the reason for this adjustment..."
                  data-testid="adjustment-reason-input"
                />
              </div>
              <Button type="submit" className="w-full" data-testid="submit-adjustment-button">
                Create Adjustment
              </Button>
            </form>
          </DialogContent>
        </Dialog>
      </div>

      {/* Adjustments Table */}
      <Card>
        <CardHeader>
          <CardTitle>All Adjustments ({adjustments.length})</CardTitle>
        </CardHeader>
        <CardContent>
          {loading ? (
            <div className="text-center py-8">Loading adjustments...</div>
          ) : adjustments.length === 0 ? (
            <div className="text-center py-8 text-gray-500">
              <ArrowRightLeft className="h-12 w-12 mx-auto mb-4 text-gray-400" />
              <p>No adjustments found</p>
            </div>
          ) : (
            <div className="overflow-x-auto">
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Reference</TableHead>
                    <TableHead>Product</TableHead>
                    <TableHead>Warehouse</TableHead>
                    <TableHead>Previous Qty</TableHead>
                    <TableHead>Counted Qty</TableHead>
                    <TableHead>Difference</TableHead>
                    <TableHead>Date</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {adjustments.map((adjustment) => (
                    <TableRow key={adjustment.id} data-testid={`adjustment-row-${adjustment.reference}`}>
                      <TableCell className="font-medium">{adjustment.reference}</TableCell>
                      <TableCell>{getProductName(adjustment.product_id)}</TableCell>
                      <TableCell>{getWarehouseName(adjustment.warehouse_id)}</TableCell>
                      <TableCell>{adjustment.previous_quantity}</TableCell>
                      <TableCell>{adjustment.counted_quantity}</TableCell>
                      <TableCell>
                        <Badge className={adjustment.difference >= 0 ? 'bg-green-100 text-green-800' : 'bg-red-100 text-red-800'}>
                          {adjustment.difference >= 0 ? '+' : ''}{adjustment.difference}
                        </Badge>
                      </TableCell>
                      <TableCell>{new Date(adjustment.created_at).toLocaleDateString()}</TableCell>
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

export default Adjustments;
