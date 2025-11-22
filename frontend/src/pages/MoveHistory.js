import React, { useState, useEffect } from 'react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table';
import { Badge } from '@/components/ui/badge';
import { getMoveHistory, getProducts, getWarehouses } from '@/services/api';
import { History, Search } from 'lucide-react';
import { toast } from 'sonner';

const MoveHistory = () => {
  const [history, setHistory] = useState([]);
  const [products, setProducts] = useState([]);
  const [warehouses, setWarehouses] = useState([]);
  const [loading, setLoading] = useState(true);
  const [filters, setFilters] = useState({
    product_id: '',
    warehouse_id: '',
    move_type: ''
  });

  useEffect(() => {
    fetchData();
  }, []);

  useEffect(() => {
    if (!loading) {
      fetchHistory();
    }
  }, [filters]);

  const fetchData = async () => {
    try {
      const [productsData, warehousesData] = await Promise.all([
        getProducts(),
        getWarehouses()
      ]);
      setProducts(productsData);
      setWarehouses(warehousesData);
      await fetchHistory();
    } catch (error) {
      toast.error('Failed to load data');
      console.error(error);
    } finally {
      setLoading(false);
    }
  };

  const fetchHistory = async () => {
    try {
      const cleanFilters = {};
      if (filters.product_id) cleanFilters.product_id = filters.product_id;
      if (filters.warehouse_id) cleanFilters.warehouse_id = filters.warehouse_id;
      if (filters.move_type) cleanFilters.move_type = filters.move_type;
      
      const historyData = await getMoveHistory(cleanFilters);
      
      // Enrich with product and warehouse names
      const enrichedHistory = historyData.map(h => ({
        ...h,
        product_name: products.find(p => p.id === h.product_id)?.name || 'Unknown',
        warehouse_name: warehouses.find(w => w.id === h.warehouse_id)?.name || 'Unknown'
      }));
      
      setHistory(enrichedHistory);
    } catch (error) {
      toast.error('Failed to load move history');
      console.error(error);
    }
  };

  const getMoveTypeColor = (type) => {
    const colors = {
      'receipt': 'bg-green-100 text-green-800',
      'delivery': 'bg-red-100 text-red-800',
      'adjustment': 'bg-yellow-100 text-yellow-800',
      'transfer_in': 'bg-blue-100 text-blue-800',
      'transfer_out': 'bg-purple-100 text-purple-800',
      'initial_stock': 'bg-gray-100 text-gray-800'
    };
    return colors[type] || 'bg-gray-100 text-gray-800';
  };

  const formatMoveType = (type) => {
    return type.split('_').map(word => word.charAt(0).toUpperCase() + word.slice(1)).join(' ');
  };

  return (
    <div className="space-y-6" data-testid="move-history-page">
      <h1 className="text-3xl font-bold text-gray-900">Move History / Stock Ledger</h1>

      {/* Filters */}
      <Card>
        <CardHeader>
          <CardTitle>Filters</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div className="space-y-2">
              <Label htmlFor="product_filter">Product</Label>
              <select
                id="product_filter"
                className="w-full px-3 py-2 border rounded-md"
                value={filters.product_id}
                onChange={(e) => setFilters({ ...filters, product_id: e.target.value })}
                data-testid="filter-product-select"
              >
                <option value="">All Products</option>
                {products.map(p => (
                  <option key={p.id} value={p.id}>{p.name} ({p.sku})</option>
                ))}
              </select>
            </div>
            <div className="space-y-2">
              <Label htmlFor="warehouse_filter">Warehouse</Label>
              <select
                id="warehouse_filter"
                className="w-full px-3 py-2 border rounded-md"
                value={filters.warehouse_id}
                onChange={(e) => setFilters({ ...filters, warehouse_id: e.target.value })}
                data-testid="filter-warehouse-select"
              >
                <option value="">All Warehouses</option>
                {warehouses.map(w => (
                  <option key={w.id} value={w.id}>{w.name}</option>
                ))}
              </select>
            </div>
            <div className="space-y-2">
              <Label htmlFor="move_type_filter">Move Type</Label>
              <select
                id="move_type_filter"
                className="w-full px-3 py-2 border rounded-md"
                value={filters.move_type}
                onChange={(e) => setFilters({ ...filters, move_type: e.target.value })}
                data-testid="filter-move-type-select"
              >
                <option value="">All Types</option>
                <option value="receipt">Receipt</option>
                <option value="delivery">Delivery</option>
                <option value="adjustment">Adjustment</option>
                <option value="transfer_in">Transfer In</option>
                <option value="transfer_out">Transfer Out</option>
                <option value="initial_stock">Initial Stock</option>
              </select>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* History Table */}
      <Card>
        <CardHeader>
          <CardTitle>Movement Records ({history.length})</CardTitle>
        </CardHeader>
        <CardContent>
          {loading ? (
            <div className="text-center py-8">Loading move history...</div>
          ) : history.length === 0 ? (
            <div className="text-center py-8 text-gray-500">
              <History className="h-12 w-12 mx-auto mb-4 text-gray-400" />
              <p>No movement records found</p>
            </div>
          ) : (
            <div className="overflow-x-auto">
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Date</TableHead>
                    <TableHead>Type</TableHead>
                    <TableHead>Product</TableHead>
                    <TableHead>Warehouse</TableHead>
                    <TableHead>Quantity</TableHead>
                    <TableHead>Reference</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {history.map((move) => (
                    <TableRow key={move.id} data-testid={`move-history-row-${move.reference}`}>
                      <TableCell>{new Date(move.created_at).toLocaleString()}</TableCell>
                      <TableCell>
                        <Badge className={getMoveTypeColor(move.move_type)}>
                          {formatMoveType(move.move_type)}
                        </Badge>
                      </TableCell>
                      <TableCell>{move.product_name}</TableCell>
                      <TableCell>{move.warehouse_name}</TableCell>
                      <TableCell>
                        <span className={move.quantity > 0 ? 'text-green-600 font-medium' : 'text-red-600 font-medium'}>
                          {move.quantity > 0 ? '+' : ''}{move.quantity}
                        </span>
                      </TableCell>
                      <TableCell className="font-mono text-sm">{move.reference}</TableCell>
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

export default MoveHistory;
