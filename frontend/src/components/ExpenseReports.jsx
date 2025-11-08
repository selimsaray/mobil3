import React, { useState, useEffect } from 'react';
import axios from 'axios';
import { Calendar, TrendingDown, TrendingUp, DollarSign, Package } from 'lucide-react';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from './ui/card';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from './ui/select';

// Lazy load recharts
let BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer;
try {
  const recharts = require('recharts');
  BarChart = recharts.BarChart;
  Bar = recharts.Bar;
  XAxis = recharts.XAxis;
  YAxis = recharts.YAxis;
  CartesianGrid = recharts.CartesianGrid;
  Tooltip = recharts.Tooltip;
  Legend = recharts.Legend;
  ResponsiveContainer = recharts.ResponsiveContainer;
} catch (e) {
  console.warn('Recharts not available, charts will be disabled');
}

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = BACKEND_URL; // Already contains /api

const ExpenseReports = ({ user }) => {
  const [expenses, setExpenses] = useState([]);
  const [loading, setLoading] = useState(true);
  const [selectedYear, setSelectedYear] = useState(new Date().getFullYear().toString());
  const [selectedMonth, setSelectedMonth] = useState(null); // null = tüm aylar
  const [selectedCategory, setSelectedCategory] = useState(null);

  const years = ['2023', '2024', '2025'];
  const categories = ['Tümü', 'Yemek', 'Ulaşım', 'Konaklama', 'Ofis', 'IT', 'Danışmanlık', 'Pazarlama', 'Diğer'];
  const months = [
    { value: 'all', label: 'Tüm Aylar' },
    { value: '1', label: 'Ocak' },
    { value: '2', label: 'Şubat' },
    { value: '3', label: 'Mart' },
    { value: '4', label: 'Nisan' },
    { value: '5', label: 'Mayıs' },
    { value: '6', label: 'Haziran' },
    { value: '7', label: 'Temmuz' },
    { value: '8', label: 'Ağustos' },
    { value: '9', label: 'Eylül' },
    { value: '10', label: 'Ekim' },
    { value: '11', label: 'Kasım' },
    { value: '12', label: 'Aralık' }
  ];

  useEffect(() => {
    loadExpenses();
  }, []);

  const loadExpenses = async () => {
    try {
      setLoading(true);
      const response = await axios.get(`${API}/expenses`, {
        withCredentials: true,
        headers: {
          'Content-Type': 'application/json',
        }
      });
      setExpenses(response.data || []);
    } catch (error) {
      console.error('Failed to load expenses:', error);
    } finally {
      setLoading(false);
    }
  };

  // Filter expenses by selected year and month
  const filteredExpenses = expenses.filter(expense => {
    const expenseDate = new Date(expense.date);
    const expenseYear = expenseDate.getFullYear().toString();
    const expenseMonth = (expenseDate.getMonth() + 1).toString();

    if (expenseYear !== selectedYear) return false;
    if (selectedMonth !== 'all' && expenseMonth !== selectedMonth) return false;
    
    // Category filter
    if (selectedCategory) {
      const hasCategory = (expense.items || []).some(item => 
        (item.category || 'Diğer') === selectedCategory
      );
      if (!hasCategory) return false;
    }
    
    return true;
  });

  // Calculate statistics
  const totalAmount = filteredExpenses.reduce((sum, exp) => sum + (exp.total_amount || 0), 0);
  
  // Group by category
  const categoryData = filteredExpenses.reduce((acc, expense) => {
    const items = expense.items || [];
    items.forEach(item => {
      const category = item.category || 'Diğer';
      if (!acc[category]) {
        acc[category] = { category, amount: 0, count: 0 };
      }
      acc[category].amount += item.qty * item.unit_price * (1 + item.vat_rate / 100);
      acc[category].count += 1;
    });
    return acc;
  }, {});

  const categoryChartData = Object.values(categoryData).sort((a, b) => b.amount - a.amount);

  // Group by month
  const monthlyData = filteredExpenses.reduce((acc, expense) => {
    const date = new Date(expense.date);
    const month = date.toLocaleDateString('tr-TR', { month: 'short' });
    
    if (!acc[month]) {
      acc[month] = { month, amount: 0 };
    }
    acc[month].amount += expense.total_amount || 0;
    return acc;
  }, {});

  const monthlyChartData = Object.values(monthlyData);

  // Calculate previous period comparison
  const currentTotal = totalAmount;
  const previousMonthExpenses = expenses.filter(expense => {
    const expenseDate = new Date(expense.date);
    const prevMonth = new Date();
    prevMonth.setMonth(prevMonth.getMonth() - 1);
    return expenseDate.getMonth() === prevMonth.getMonth() && 
           expenseDate.getFullYear() === prevMonth.getFullYear();
  });
  const previousTotal = previousMonthExpenses.reduce((sum, exp) => sum + (exp.total_amount || 0), 0);
  const changePercentage = previousTotal > 0 
    ? ((currentTotal - previousTotal) / previousTotal * 100).toFixed(1)
    : 0;

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-[400px]">
        <div className="text-center">
          <div className="w-16 h-16 border-4 border-indigo-500 border-t-transparent rounded-full animate-spin mx-auto mb-4"></div>
          <p className="text-slate-600">Raporlar yükleniyor...</p>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex justify-between items-center">
        <div>
          <h2 className="text-2xl font-bold text-slate-900">Masraf Raporları</h2>
          <p className="text-sm text-slate-600 mt-1">
            {selectedCategory ? `Kategori: ${selectedCategory}` : 'Masraflarınızın detaylı analizi'}
          </p>
        </div>
        {selectedCategory && (
          <button
            onClick={() => setSelectedCategory(null)}
            className="px-3 py-1 text-sm bg-indigo-100 text-indigo-700 rounded-full hover:bg-indigo-200 transition-colors"
          >
            Filtreyi Temizle ×
          </button>
        )}
      </div>

      {/* Filters */}
      <div className="grid grid-cols-2 gap-4">
        <Select value={selectedYear} onValueChange={setSelectedYear}>
          <SelectTrigger>
            <SelectValue placeholder="Yıl Seçin" />
          </SelectTrigger>
          <SelectContent>
            {years.map(year => (
              <SelectItem key={year} value={year}>{year}</SelectItem>
            ))}
          </SelectContent>
        </Select>

        <Select value={selectedMonth} onValueChange={setSelectedMonth}>
          <SelectTrigger>
            <SelectValue placeholder="Ay Seçin" />
          </SelectTrigger>
          <SelectContent>
            {months.map(month => (
              <SelectItem key={month.value} value={month.value}>{month.label}</SelectItem>
            ))}
          </SelectContent>
        </Select>
      </div>

      {/* Stats Cards */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium text-slate-600">Toplam Masraf</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="flex items-center gap-2">
              <DollarSign className="w-8 h-8 text-indigo-600" />
              <div>
                <p className="text-2xl font-bold text-slate-900">
                  ₺{totalAmount.toLocaleString('tr-TR', { minimumFractionDigits: 2 })}
                </p>
                <p className={`text-sm flex items-center gap-1 ${changePercentage >= 0 ? 'text-red-600' : 'text-green-600'}`}>
                  {changePercentage >= 0 ? <TrendingUp className="w-4 h-4" /> : <TrendingDown className="w-4 h-4" />}
                  {Math.abs(changePercentage)}% vs önceki ay
                </p>
              </div>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium text-slate-600">Fatura Sayısı</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="flex items-center gap-2">
              <Calendar className="w-8 h-8 text-blue-600" />
              <div>
                <p className="text-2xl font-bold text-slate-900">{filteredExpenses.length}</p>
                <p className="text-sm text-slate-500">Toplam fatura</p>
              </div>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium text-slate-600">Ortalama Tutar</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="flex items-center gap-2">
              <Package className="w-8 h-8 text-purple-600" />
              <div>
                <p className="text-2xl font-bold text-slate-900">
                  ₺{filteredExpenses.length > 0 ? (totalAmount / filteredExpenses.length).toLocaleString('tr-TR', { minimumFractionDigits: 2 }) : '0.00'}
                </p>
                <p className="text-sm text-slate-500">Fatura başına</p>
              </div>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Category Breakdown - Interactive */}
      <Card>
        <CardHeader>
          <CardTitle>Kategoriye Göre Masraflar</CardTitle>
          <CardDescription>Tıklayarak detayları görüntüleyin</CardDescription>
        </CardHeader>
        <CardContent>
          <div className="space-y-3">
            {categoryChartData.map(cat => {
              const percentage = ((cat.amount / totalAmount) * 100).toFixed(1);
              const isSelected = selectedCategory === cat.category;
              return (
                <div 
                  key={cat.category} 
                  className={`space-y-2 p-3 rounded-lg cursor-pointer transition-all ${
                    isSelected 
                      ? 'bg-indigo-50 border-2 border-indigo-500 shadow-md' 
                      : 'hover:bg-slate-50 border-2 border-transparent'
                  }`}
                  onClick={() => setSelectedCategory(isSelected ? null : cat.category)}
                >
                  <div className="flex justify-between items-center">
                    <div className="flex items-center gap-3">
                      <div 
                        className={`w-4 h-4 rounded-full ${isSelected ? 'bg-indigo-600' : 'bg-slate-400'}`}
                      ></div>
                      <span className={`font-medium ${isSelected ? 'text-indigo-900' : 'text-slate-700'}`}>
                        {cat.category}
                      </span>
                      <span className="text-xs text-slate-500">({cat.count} fatura)</span>
                    </div>
                    <div className="text-right">
                      <span className={`font-bold ${isSelected ? 'text-indigo-900' : 'text-slate-900'}`}>
                        ₺{cat.amount.toLocaleString('tr-TR', { minimumFractionDigits: 2 })}
                      </span>
                      <span className={`text-sm ml-2 ${isSelected ? 'text-indigo-700' : 'text-slate-500'}`}>
                        {percentage}%
                      </span>
                    </div>
                  </div>
                  <div className="w-full bg-slate-200 rounded-full h-3 overflow-hidden">
                    <div 
                      className={`h-3 rounded-full transition-all duration-300 ${
                        isSelected ? 'bg-indigo-600' : 'bg-slate-400'
                      }`}
                      style={{ width: `${percentage}%` }}
                    ></div>
                  </div>
                  {isSelected && (
                    <div className="mt-2 pt-2 border-t border-indigo-200">
                      <p className="text-xs text-indigo-700">
                        Ortalama: ₺{(cat.amount / cat.count).toLocaleString('tr-TR', { minimumFractionDigits: 2 })} / fatura
                      </p>
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        </CardContent>
      </Card>

      {/* Monthly Trend Chart - Modern Gradient Bars */}
      {selectedMonth === 'all' && monthlyChartData.length > 0 && (
        <Card>
          <CardHeader>
            <CardTitle>Aylık Masraf Trendi</CardTitle>
            <CardDescription>Kategoriye göre aylık masraf dağılımı - Tıklayarak detay görün</CardDescription>
          </CardHeader>
          <CardContent>
            <div className="space-y-8">
              {categoryChartData.map((cat, idx) => {
                const maxAmount = Math.max(...categoryChartData.map(c => c.amount));
                const widthPercentage = (cat.amount / maxAmount) * 100;
                const isSelected = selectedCategory === cat.category;
                
                // Gradient color palette
                const gradients = [
                  'from-purple-500 to-pink-500',
                  'from-blue-500 to-cyan-500',
                  'from-green-500 to-emerald-500',
                  'from-yellow-500 to-orange-500',
                  'from-red-500 to-rose-500',
                  'from-indigo-500 to-purple-500',
                  'from-teal-500 to-green-500',
                  'from-orange-500 to-red-500'
                ];
                
                const gradientClass = gradients[idx % gradients.length];
                
                return (
                  <div 
                    key={cat.category}
                    className={`group cursor-pointer transition-all duration-300 ${
                      isSelected ? 'scale-105' : 'hover:scale-102'
                    }`}
                    onClick={() => setSelectedCategory(isSelected ? null : cat.category)}
                  >
                    <div className="flex justify-between items-center mb-2">
                      <div className="flex items-center gap-3">
                        <span className={`font-bold text-lg ${
                          isSelected ? 'text-indigo-900' : 'text-slate-800'
                        }`}>
                          {cat.category}
                        </span>
                        <span className="text-sm text-slate-500">
                          {cat.count} fatura
                        </span>
                      </div>
                      <span className={`font-bold text-xl ${
                        isSelected ? 'text-indigo-900' : 'text-slate-900'
                      }`}>
                        ₺{cat.amount.toLocaleString('tr-TR', { minimumFractionDigits: 0 })}
                      </span>
                    </div>
                    
                    {/* Modern Gradient Bar */}
                    <div className="relative h-16 bg-slate-100 rounded-2xl overflow-hidden shadow-inner">
                      <div 
                        className={`absolute inset-y-0 left-0 bg-gradient-to-r ${gradientClass} rounded-2xl transition-all duration-500 ease-out flex items-center justify-end px-6 ${
                          isSelected ? 'shadow-2xl' : 'shadow-lg group-hover:shadow-xl'
                        }`}
                        style={{ width: `${widthPercentage}%` }}
                      >
                        <div className="text-white font-bold text-lg drop-shadow-lg">
                          {((cat.amount / totalAmount) * 100).toFixed(1)}%
                        </div>
                      </div>
                      
                      {/* Animated shimmer effect on hover */}
                      <div className="absolute inset-0 bg-gradient-to-r from-transparent via-white/20 to-transparent -translate-x-full group-hover:translate-x-full transition-transform duration-1000 ease-in-out"></div>
                    </div>
                    
                    {/* Expanded Details */}
                    {isSelected && (
                      <div className="mt-4 p-4 bg-gradient-to-br from-indigo-50 to-purple-50 rounded-xl border-2 border-indigo-200 animate-in fade-in slide-in-from-top-2 duration-300">
                        <div className="grid grid-cols-3 gap-4 text-center">
                          <div>
                            <p className="text-sm text-slate-600">Toplam</p>
                            <p className="text-lg font-bold text-indigo-900">
                              ₺{cat.amount.toLocaleString('tr-TR')}
                            </p>
                          </div>
                          <div>
                            <p className="text-sm text-slate-600">Ortalama</p>
                            <p className="text-lg font-bold text-indigo-900">
                              ₺{(cat.amount / cat.count).toLocaleString('tr-TR', { maximumFractionDigits: 0 })}
                            </p>
                          </div>
                          <div>
                            <p className="text-sm text-slate-600">Adet</p>
                            <p className="text-lg font-bold text-indigo-900">
                              {cat.count}
                            </p>
                          </div>
                        </div>
                      </div>
                    )}
                  </div>
                );
              })}
            </div>
            
            {/* Legend */}
            <div className="mt-6 pt-4 border-t border-slate-200">
              <p className="text-xs text-slate-500 text-center">
                💡 Kategorilere tıklayarak detayları görebilir ve filtreleyebilirsiniz
              </p>
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  );
};

export default ExpenseReports;
