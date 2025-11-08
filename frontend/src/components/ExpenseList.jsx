import React, { useState, useEffect, useRef } from 'react';
import axios from 'axios';
import { Button } from './ui/button';
import { Input } from './ui/input';
import { Label } from './ui/label';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from './ui/select';
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from './ui/dialog';
import { Badge } from './ui/badge';
import { toast } from 'sonner';
import { Upload, FileText, Eye, CheckCircle, XCircle, Clock, Camera, Image, Edit, Save, X, Send, ZoomIn } from 'lucide-react';
import { Camera as CapCamera } from '@capacitor/camera';
import { Capacitor } from '@capacitor/core';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
// BACKEND_URL already contains /api path
const API = BACKEND_URL;

const ExpenseList = ({ user }) => {
  const [expenses, setExpenses] = useState([]);
  const [workflows, setWorkflows] = useState([]);
  const [selectedWorkflow, setSelectedWorkflow] = useState('');
  const [selectedFile, setSelectedFile] = useState(null);
  const [receiptType, setReceiptType] = useState('auto'); // 'auto', 'kasa' or 'bilgi'
  const [isUploading, setIsUploading] = useState(false);
  const [selectedExpenseIds, setSelectedExpenseIds] = useState([]);
  const [isSendingToSap, setIsSendingToSap] = useState(false);
  const [showUploadDialog, setShowUploadDialog] = useState(false);
  const [showDetailDialog, setShowDetailDialog] = useState(false);
  const [selectedExpense, setSelectedExpense] = useState(null);
  const [expenseDetails, setExpenseDetails] = useState(null);
  const [loadingDetails, setLoadingDetails] = useState(false);
  const [showImageLightbox, setShowImageLightbox] = useState(false);
  const [isEditMode, setIsEditMode] = useState(false);
  const [editedExpense, setEditedExpense] = useState(null);
  const [description, setDescription] = useState('');
  const fileInputRef = useRef(null);

  useEffect(() => {
    loadExpenses();
    loadWorkflows();
    
    // Workflow yükleme timeout - 2 saniye sonra fallback kontrol
    setTimeout(() => {
      if (workflows.length === 0 && !isUploading) {
        console.log('⚠️ Workflow timeout - Creating fallback');
        createFallbackWorkflow();
      }
    }, 2000);
  }, []);

  // Calculate monthly stats
  const currentMonth = new Date().getMonth();
  const currentYear = new Date().getFullYear();
  
  const monthlyExpenses = expenses.filter(exp => {
    const expDate = new Date(exp.created_at);
    return expDate.getMonth() === currentMonth && expDate.getFullYear() === currentYear;
  });
  
  const monthlyTotal = monthlyExpenses.reduce((sum, exp) => sum + (exp.totals?.gross || 0), 0);
  const monthlyCount = monthlyExpenses.length;

  const loadExpenses = async () => {
    try {
      const response = await axios.get(`${API}/expenses`, { withCredentials: true });
      setExpenses(response.data);
    } catch (error) {
      console.error('Failed to load expenses:', error);
    }
  };

  const loadWorkflows = async () => {
    try {
      console.log('Loading workflows from API...');
      const response = await axios.get(`${API}/workflows`, { withCredentials: true });
      console.log('Workflows response:', response.data);
      
      setWorkflows(response.data);
      if (response.data.length > 0) {
        setSelectedWorkflow(response.data[0].id);
        console.log('Selected workflow:', response.data[0].id);
      } else {
        // Workflow yoksa fallback
        console.log('No workflows found, creating fallback');
        createFallbackWorkflow();
      }
    } catch (error) {
      console.error('Failed to load workflows:', error);
      console.log('Creating fallback workflow due to error');
      // Fallback: Create a default workflow if none exist
      createFallbackWorkflow();
    }
  };

  const createFallbackWorkflow = () => {
    console.log('Creating fallback workflow...');
    const defaultWorkflow = {
      id: 'default-workflow-id',
      name: 'Varsayılan Fatura İşleme',
      nodes: [],
      edges: []
    };
    setWorkflows([defaultWorkflow]);
    setSelectedWorkflow(defaultWorkflow.id);
    console.log('Fallback workflow created:', defaultWorkflow);
    toast.info('Varsayılan workflow kullanılıyor', { duration: 2000 });
  };

  const [uploadProgress, setUploadProgress] = useState({ current: 0, total: 0 });
  const [uploadResults, setUploadResults] = useState([]);

  const handleFileChange = (e) => {
    const files = Array.from(e.target.files);
    if (files.length > 0) {
      setSelectedFile(files); // Array of files
    }
  };

  // Convert base64 to File object
  const base64ToFile = async (base64String, fileName) => {
    const response = await fetch(base64String);
    const blob = await response.blob();
    return new File([blob], fileName, { type: blob.type });
  };

  // Take photo with camera
  const handleTakePhoto = async () => {
    try {
      const photo = await CapCamera.getPhoto({
        quality: 90,
        allowEditing: false,
        resultType: 'dataUrl', // base64 string
        source: 'camera'
      });

      const file = await base64ToFile(photo.dataUrl, `camera_${Date.now()}.jpg`);
      setSelectedFile([file]);
      toast.success('Fotoğraf çekildi!');
    } catch (error) {
      console.error('Camera error:', error);
      if (error.message !== 'User cancelled photos app') {
        toast.error('Kamera erişimi başarısız: ' + error.message);
      }
    }
  };

  // Pick photo from gallery
  const handlePickFromGallery = async () => {
    try {
      const photo = await CapCamera.getPhoto({
        quality: 90,
        allowEditing: false,
        resultType: 'dataUrl',
        source: 'photos'
      });

      const file = await base64ToFile(photo.dataUrl, `gallery_${Date.now()}.jpg`);
      setSelectedFile([file]);
      toast.success('Fotoğraf seçildi!');
    } catch (error) {
      console.error('Gallery error:', error);
      if (error.message !== 'User cancelled photos app') {
        toast.error('Galeri erişimi başarısız: ' + error.message);
      }
    }
  };

  // Check if running on native platform
  const isNativePlatform = Capacitor.isNativePlatform();

  const uploadExpense = async () => {
    const files = Array.isArray(selectedFile) ? selectedFile : [selectedFile];
    
    if (!files.length || !selectedWorkflow) {
      toast.error('Lütfen workflow ve dosya seçin');
      return;
    }

    setIsUploading(true);
    setUploadProgress({ current: 0, total: files.length });
    setUploadResults([]);
    
    const results = [];
    const processingExpenses = []; // Track expense IDs for background processing

    for (let i = 0; i < files.length; i++) {
      const file = files[i];
      setUploadProgress({ current: i + 1, total: files.length });
      
      try {
        const formData = new FormData();
        formData.append('file', file);
        formData.append('workflow_id', selectedWorkflow);
        
        // Sadece manuel seçim varsa gönder, "auto" ise LLM tespit etsin
        if (receiptType && receiptType !== 'auto') {
          formData.append('receipt_type', receiptType);
        }
        
        formData.append('provider', 'openai');
        formData.append('model', 'gpt-5');

        // ASENKRON YÜKLEME: Backend hemen yanıt dönecek, AI işleme arka planda
        const response = await axios.post(`${API}/expenses/upload`, formData, {
          withCredentials: true,
          headers: { 'Content-Type': 'multipart/form-data' },
          onUploadProgress: (progressEvent) => {
            const percentCompleted = Math.round((progressEvent.loaded * 100) / progressEvent.total);
            console.log(`Upload progress: ${percentCompleted}%`);
          }
        });

        results.push({ file: file.name, success: true, data: response.data });
        processingExpenses.push(response.data.expense_id);
        
        // Hemen başarı mesajı - AI işleme arka planda devam edecek
        toast.success(`✅ ${file.name} yüklendi! AI işleme başladı...`, {
          duration: 2000
        });
      } catch (error) {
        console.error('Upload error:', error);
        results.push({ file: file.name, success: false, error: error.response?.data?.detail || error.message });
        toast.error(`❌ ${file.name} yüklenemedi: ${error.response?.data?.detail || error.message}`);
      }
    }

    setUploadResults(results);
    setIsUploading(false);
    
    const successCount = results.filter(r => r.success).length;
    const failCount = results.filter(r => !r.success).length;
    
    // Dialog'u HEMEN kapat - arka planda işlem devam edecek
    if (successCount > 0) {
      toast.info(`🤖 ${successCount} fatura AI ile analiz ediliyor...`, {
        duration: 3000
      });
      
      // Dialog hemen kapanır
      setShowUploadDialog(false);
      setSelectedFile(null);
      if (fileInputRef.current) {
        fileInputRef.current.value = '';
      }
      
      // Listeyi HEMEN güncelle - placeholder faturalar görünsün
      loadExpenses();
      
      // Arka planda işlemi takip et
      monitorProcessingExpenses(processingExpenses);
    } else if (failCount > 0) {
      toast.error(`${failCount} fatura yüklenemedi`);
    }
  };

  // Arka planda işlenen faturaları izle - sessizce güncelle
  const monitorProcessingExpenses = async (expenseIds) => {
    const processedIds = new Set();
    
    const checkInterval = setInterval(async () => {
      try {
        for (const expenseId of expenseIds) {
          // Zaten işlenmiş olanları atla
          if (processedIds.has(expenseId)) continue;
          
          const response = await axios.get(`${API}/expenses/status/${expenseId}`, { 
            withCredentials: true 
          });
          
          if (response.data.status === 'completed') {
            processedIds.add(expenseId);
            
            // Sessizce listeyi güncelle - kullanıcı fark etmeden
            await loadExpenses();
            
            // Tüm işlemler tamamlandı mı?
            if (processedIds.size === expenseIds.length) {
              clearInterval(checkInterval);
              toast.success(`✅ ${expenseIds.length} fatura analizi tamamlandı!`, {
                duration: 2000
              });
            }
          } else if (response.data.status === 'failed') {
            processedIds.add(expenseId);
            toast.error(`❌ Fatura analizi başarısız`, { duration: 2000 });
            
            if (processedIds.size === expenseIds.length) {
              clearInterval(checkInterval);
            }
          }
        }
      } catch (error) {
        console.error('Status check error:', error);
      }
    }, 3000); // Her 3 saniyede bir kontrol et
    
    // 2 dakika sonra timeout
    setTimeout(() => {
      clearInterval(checkInterval);
      if (processedIds.size < expenseIds.length) {
        console.log('Timeout: Some expenses still processing');
      }
    }, 120000);
  };

  const getStatusBadge = (status) => {
    switch (status) {
      case 'approved':
        return <Badge className="bg-green-500" data-testid="status-approved"><CheckCircle className="w-3 h-3 mr-1" />Onaylandı</Badge>;
      case 'rejected':
        return <Badge className="bg-red-500" data-testid="status-rejected"><XCircle className="w-3 h-3 mr-1" />Reddedildi</Badge>;
      case 'processing':
        return <Badge className="bg-blue-500" data-testid="status-processing"><Clock className="w-3 h-3 mr-1" />İşleniyor</Badge>;
      case 'pending':
        return <Badge className="bg-amber-500" data-testid="status-pending"><Clock className="w-3 h-3 mr-1" />Bekliyor</Badge>;
      default:
        return <Badge className="bg-blue-500" data-testid="status-processing"><Clock className="w-3 h-3 mr-1" />İşleniyor</Badge>;
    }
  };

  const openExpenseDetail = async (expense) => {
    setSelectedExpense(expense);
    setEditedExpense(JSON.parse(JSON.stringify(expense))); // Deep clone
    setShowDetailDialog(true);
    setExpenseDetails(null);
    setLoadingDetails(true);
    setIsEditMode(false);
    
    try {
      const response = await axios.get(`${API}/expenses/${expense.id}/details`, { 
        withCredentials: true 
      });
      setExpenseDetails(response.data);
    } catch (error) {
      console.error('Failed to load expense details:', error);
      toast.error('Fatura detayları yüklenemedi');
    } finally {
      setLoadingDetails(false);
    }
  };

  const handleEditExpense = () => {
    if (selectedExpense.sap_transferred) {
      toast.error('SAP\'ye gönderilmiş faturalar düzenlenemez');
      return;
    }
    setIsEditMode(true);
  };

  const handleCancelEdit = () => {
    setEditedExpense(JSON.parse(JSON.stringify(selectedExpense)));
    setIsEditMode(false);
  };

  const handleSaveExpense = async () => {
    try {
      const response = await axios.patch(`${API}/expenses/${editedExpense.id}`, editedExpense, {
        withCredentials: true,
        headers: { 'Content-Type': 'application/json' }
      });
      
      toast.success('Fatura başarıyla güncellendi');
      setSelectedExpense(editedExpense);
      setExpenses(expenses.map(exp => 
        exp.id === editedExpense.id ? editedExpense : exp
      ));
      setIsEditMode(false);
      loadExpenses(); // Reload to get fresh data
    } catch (error) {
      console.error('Failed to update expense:', error);
      toast.error('Fatura güncellenemedi: ' + (error.response?.data?.detail || error.message));
    }
  };

  const handleDeleteExpense = async () => {
    if (selectedExpense.sap_transferred) {
      toast.error('SAP\'ye gönderilmiş faturalar silinemez');
      return;
    }

    if (!window.confirm('Bu faturayı silmek istediğinizden emin misiniz?')) {
      return;
    }

    try {
      await axios.delete(`${API}/expenses/${selectedExpense.id}`, {
        withCredentials: true
      });
      
      toast.success('Fatura başarıyla silindi');
      setShowDetailDialog(false);
      setExpenses(expenses.filter(exp => exp.id !== selectedExpense.id));
      loadExpenses(); // Reload to update counts
    } catch (error) {
      console.error('Failed to delete expense:', error);
      toast.error('Fatura silinemedi: ' + (error.response?.data?.detail || error.message));
    }
  };

  const toggleExpenseSelection = (expenseId) => {
    setSelectedExpenseIds(prev => 
      prev.includes(expenseId) 
        ? prev.filter(id => id !== expenseId)
        : [...prev, expenseId]
    );
  };

  const toggleSelectAll = () => {
    const eligibleExpenses = expenses.filter(exp => !exp.sap_transferred);
    if (selectedExpenseIds.length === eligibleExpenses.length) {
      setSelectedExpenseIds([]);
    } else {
      setSelectedExpenseIds(eligibleExpenses.map(exp => exp.id));
    }
  };

  const sendToSap = async () => {
    if (selectedExpenseIds.length === 0) {
      toast.error('Lütfen en az bir fatura seçin');
      return;
    }

    if (!window.confirm(`${selectedExpenseIds.length} faturayı SAP'ye göndermek istediğinizden emin misiniz?`)) {
      return;
    }

    setIsSendingToSap(true);
    try {
      const response = await axios.post(`${API}/expenses/bulk-sap-transfer`, {
        expense_ids: selectedExpenseIds
      }, {
        withCredentials: true,
        headers: { 'Content-Type': 'application/json' }
      });

      toast.success(`${selectedExpenseIds.length} fatura SAP'ye başarıyla gönderildi`);
      setSelectedExpenseIds([]);
      loadExpenses(); // Reload to update SAP status
    } catch (error) {
      console.error('Failed to send to SAP:', error);
      toast.error('SAP\'ye gönderim başarısız: ' + (error.response?.data?.detail || error.message));
    } finally {
      setIsSendingToSap(false);
    }
  };

  const updateExpenseField = (field, value) => {
    setEditedExpense(prev => ({
      ...prev,
      [field]: value
    }));
  };

  const updateExpenseItem = (index, field, value) => {
    setEditedExpense(prev => {
      const newItems = [...prev.items];
      const item = { ...newItems[index] };
      
      // Update the field
      if (field === 'quantity' || field === 'qty') {
        item.quantity = parseFloat(value) || 0;
        item.qty = parseFloat(value) || 0; // Keep both for compatibility
      } else if (field === 'unit_price' || field === 'vat_rate') {
        item[field] = parseFloat(value) || 0;
      } else {
        item[field] = value;
      }
      
      // Recalculate item total
      const qty = item.quantity || item.qty || 1;
      const unitPrice = item.unit_price || 0;
      const vatRate = item.vat_rate || 18;
      
      const subtotal = qty * unitPrice;
      const vatAmount = subtotal * (vatRate / 100);
      item.total = subtotal + vatAmount;
      
      newItems[index] = item;
      
      // Recalculate totals
      const totals = computeTotalsFromItems(newItems);
      
      return {
        ...prev,
        items: newItems,
        totals: totals
      };
    });
  };

  const computeTotalsFromItems = (items) => {
    let net = 0;
    let vat = 0;
    
    items.forEach(item => {
      const qty = item.quantity || item.qty || 1;
      const unitPrice = item.unit_price || 0;
      const vatRate = item.vat_rate || 18;
      
      const subtotal = qty * unitPrice;
      const vatAmount = subtotal * (vatRate / 100);
      net += subtotal;
      vat += vatAmount;
    });
    
    return {
      net: parseFloat(net.toFixed(2)),
      vat: parseFloat(vat.toFixed(2)),
      gross: parseFloat((net + vat).toFixed(2))
    };
  };

  const updateSapStatus = async (expenseId, transferred) => {
    try {
      const formData = new FormData();
      formData.append('transferred', transferred);
      
      await axios.patch(`${API}/expenses/${expenseId}/sap-status`, formData, {
        withCredentials: true
      });
      
      toast.success(transferred ? 'SAP\'ye aktarıldı olarak işaretlendi' : 'SAP aktarımı iptal edildi');
      
      // Update local state
      setExpenses(expenses.map(exp => 
        exp.id === expenseId ? { ...exp, sap_transferred: transferred } : exp
      ));
      
      if (selectedExpense && selectedExpense.id === expenseId) {
        setSelectedExpense({ ...selectedExpense, sap_transferred: transferred });
      }
    } catch (error) {
      console.error('Failed to update SAP status:', error);
      toast.error('SAP durumu güncellenemedi');
    }
  };

  return (
    <div data-testid="expense-list">
      {/* Monthly Summary Card */}
      <div className="bg-gradient-to-br from-indigo-500 to-purple-600 rounded-2xl p-6 mb-6 text-white">
        <div className="flex items-center justify-between">
          <div>
            <h3 className="text-lg font-semibold opacity-90">Bu Ay</h3>
            <p className="text-3xl font-bold">{monthlyTotal.toFixed(2)} ₺</p>
            <p className="text-sm opacity-75">{monthlyCount} fatura</p>
          </div>
          <div className="bg-white/20 backdrop-blur-sm rounded-xl p-3">
            <FileText className="w-8 h-8" />
          </div>
        </div>
        {/* Kategori Bazlı Özet */}
        {monthlyExpenses.length > 0 && (
          <div className="mt-4">
            <h4 className="text-sm font-semibold opacity-90 mb-3">Kategori Dağılımı</h4>
            <div className="grid grid-cols-2 gap-3">
              {(() => {
                // Tüm kategorileri topla
                const categoryTotals = {};
                monthlyExpenses.forEach(expense => {
                  expense.items?.forEach(item => {
                    const category = item.category || 'Diğer';
                    const itemTotal = (item.quantity || item.qty || 1) * (item.unit_price || 0);
                    const vatAmount = itemTotal * ((item.vat_rate || 18) / 100);
                    const total = itemTotal + vatAmount;
                    categoryTotals[category] = (categoryTotals[category] || 0) + total;
                  });
                });

                // En yüksek 4 kategoriyi göster
                const topCategories = Object.entries(categoryTotals)
                  .sort((a, b) => b[1] - a[1])
                  .slice(0, 4);

                const categoryIcons = {
                  'Yemek': '🍽️',
                  'Ulaşım': '🚗',
                  'Konaklama': '🏨',
                  'Ofis': '🏢',
                  'IT': '💻',
                  'Danışmanlık': '📊',
                  'Pazarlama': '📢',
                  'Diğer': '📦'
                };

                if (topCategories.length === 0) {
                  return (
                    <div className="col-span-2 text-center py-3 opacity-75 text-sm">
                      Henüz kategori bilgisi yok
                    </div>
                  );
                }

                return topCategories.map(([category, total]) => (
                  <div key={category} className="bg-white/10 backdrop-blur-sm rounded-lg p-3 border border-white/10">
                    <p className="text-xs opacity-75 flex items-center gap-1">
                      <span>{categoryIcons[category] || '📦'}</span>
                      {category}
                    </p>
                    <p className="font-bold text-lg">{total.toFixed(2)} ₺</p>
                  </div>
                ));
              })()}
            </div>
          </div>
        )}
        
        {/* SAP Transfer Summary */}
        <div className="mt-4 border-t border-white/20 pt-4">
          <div className="flex gap-3 mb-3">
            <div className="bg-green-500/20 rounded-lg p-3 flex-1">
              <p className="text-xs opacity-75">SAP'ye Aktarılan</p>
              <p className="font-bold">{monthlyExpenses.filter(e => e.sap_transferred).length} fatura</p>
              <p className="text-xs opacity-75 mt-1">
                {monthlyExpenses.filter(e => e.sap_transferred).reduce((sum, e) => sum + (e.totals?.gross || 0), 0).toFixed(2)} TRY
              </p>
            </div>
            <div className="bg-orange-500/20 rounded-lg p-3 flex-1">
              <p className="text-xs opacity-75">Seçilen</p>
              <p className="font-bold">{selectedExpenseIds.length} fatura</p>
              <p className="text-xs opacity-75 mt-1">
                {expenses.filter(e => selectedExpenseIds.includes(e.id)).reduce((sum, e) => sum + (e.totals?.gross || 0), 0).toFixed(2)} TRY
              </p>
            </div>
          </div>
          <Button 
            onClick={sendToSap}
            disabled={selectedExpenseIds.length === 0 || isSendingToSap}
            className="w-full bg-green-600 hover:bg-green-700 gap-2"
          >
            <Send className="w-4 h-4" />
            {isSendingToSap ? 'Gönderiliyor...' : `SAP'ye Aktar (${selectedExpenseIds.length})`}
          </Button>
        </div>
      </div>

      {/* Header */}
      <div className="flex items-center justify-between mb-6">
        <h2 className="text-2xl font-bold text-slate-900">Faturalar</h2>
        <Dialog open={showUploadDialog} onOpenChange={setShowUploadDialog}>
          <DialogTrigger asChild>
            <Button data-testid="upload-expense-btn" className="gap-2">
              <Upload className="w-4 h-4" />
              Fatura Yükle
            </Button>
          </DialogTrigger>
          <DialogContent>
            <DialogHeader>
              <DialogTitle>Fatura Yükle</DialogTitle>
              <DialogDescription>
                Fatura resmini yükleyin. AI ile otomatik işlenecek.
              </DialogDescription>
            </DialogHeader>
            <div className="space-y-4 mt-4">
              <div>
                <Label htmlFor="workflow">Workflow</Label>
                <Select value={selectedWorkflow} onValueChange={setSelectedWorkflow}>
                  <SelectTrigger data-testid="select-workflow">
                    <SelectValue placeholder="Workflow seçin" />
                  </SelectTrigger>
                  <SelectContent>
                    {workflows.map((wf) => (
                      <SelectItem key={wf.id} value={wf.id}>
                        {wf.name}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>
              
              <div>
                <Label htmlFor="receiptType">Fiş Tipi (Opsiyonel - AI Otomatik Tespit Eder)</Label>
                <Select value={receiptType} onValueChange={setReceiptType}>
                  <SelectTrigger data-testid="select-receipt-type">
                    <SelectValue placeholder="Otomatik tespit edilecek" />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="auto">
                      <div className="flex flex-col items-start">
                        <span className="font-medium">🤖 Otomatik Tespit</span>
                        <span className="text-xs text-slate-500">AI fiş tipini ve ETTN'yi otomatik belirler (Önerilen)</span>
                      </div>
                    </SelectItem>
                    <SelectItem value="kasa">
                      <div className="flex flex-col items-start">
                        <span className="font-medium">🧾 Kasa Fişi</span>
                        <span className="text-xs text-slate-500">Normal adisyon, yazarkasa fişi</span>
                      </div>
                    </SelectItem>
                    <SelectItem value="bilgi">
                      <div className="flex flex-col items-start">
                        <span className="font-medium">📄 Bilgi Fişi</span>
                        <span className="text-xs text-slate-500">e-Arşiv/e-Fatura (ETTN çıkarılır)</span>
                      </div>
                    </SelectItem>
                  </SelectContent>
                </Select>
                <p className="text-xs text-blue-600 mt-2 flex items-start gap-1">
                  <span>💡</span>
                  <span>AI, faturanın tipini (Kasa/Bilgi) ve varsa ETTN numarasını otomatik tespit eder. Manuel seçim opsiyoneldir.</span>
                </p>
                {receiptType === 'bilgi' && (
                  <p className="text-xs text-amber-600 mt-2 flex items-start gap-1">
                    <span>ℹ️</span>
                    <span>Bilgi Fişi seçildi - ETTN numarası aranacak ve e-Arşiv/e-Fatura ile eşleştirilecektir.</span>
                  </p>
                )}
              </div>
              
              <div>
                <Label>Fatura Resmi</Label>
                <div className="grid grid-cols-2 gap-3 mt-2">
                  <Button
                    type="button"
                    variant="outline"
                    onClick={() => {
                      if (isNativePlatform) {
                        handleTakePhoto();
                      } else {
                        if (fileInputRef.current) {
                          fileInputRef.current.setAttribute('capture', 'environment');
                          fileInputRef.current.click();
                        }
                      }
                    }}
                    className="flex flex-col gap-2 h-20"
                  >
                    <Camera className="w-5 h-5" />
                    <span className="text-xs">{isNativePlatform ? 'Fotoğraf Çek' : 'Kamera'}</span>
                  </Button>
                  
                  <Button
                    type="button"
                    variant="outline"
                    onClick={() => {
                      if (isNativePlatform) {
                        handlePickFromGallery();
                      } else {
                        if (fileInputRef.current) {
                          fileInputRef.current.removeAttribute('capture');
                          fileInputRef.current.click();
                        }
                      }
                    }}
                    className="flex flex-col gap-2 h-20"
                  >
                    <Image className="w-5 h-5" />
                    <span className="text-xs">Galeri</span>
                  </Button>
                </div>
                
                <Input
                  ref={fileInputRef}
                  data-testid="file-input"
                  type="file"
                  accept="image/*"
                  multiple
                  onChange={handleFileChange}
                  className="hidden"
                />
                
                {selectedFile && (
                  <div className="mt-3 p-3 bg-green-50 border border-green-200 rounded-lg">
                    <p className="text-sm text-green-700 font-medium">
                      ✓ Seçili: {Array.isArray(selectedFile) ? `${selectedFile.length} dosya` : selectedFile.name}
                    </p>
                    {Array.isArray(selectedFile) && selectedFile.length > 1 && (
                      <div className="mt-2 space-y-1">
                        {selectedFile.map((file, index) => (
                          <p key={index} className="text-xs text-green-600">
                            • {file.name}
                          </p>
                        ))}
                      </div>
                    )}
                  </div>
                )}
              </div>
              
              {/* Upload Progress */}
              {isUploading && uploadProgress.total > 0 && (
                <div className="mt-4 p-4 bg-blue-50 border border-blue-200 rounded-lg">
                  <div className="flex items-center justify-between mb-2">
                    <div className="flex items-center gap-2">
                      <div className="animate-spin rounded-full h-4 w-4 border-2 border-blue-600 border-t-transparent"></div>
                      <span className="text-sm font-medium text-blue-700">
                        AI İşleniyor... Lütfen bekleyin
                      </span>
                    </div>
                    <span className="text-sm text-blue-600 font-bold">{uploadProgress.current}/{uploadProgress.total}</span>
                  </div>
                  <div className="w-full bg-blue-200 rounded-full h-2.5 mb-2">
                    <div 
                      className="bg-blue-600 h-2.5 rounded-full transition-all duration-300"
                      style={{ width: `${(uploadProgress.current / uploadProgress.total) * 100}%` }}
                    ></div>
                  </div>
                  <p className="text-xs text-blue-600 mt-2">
                    🤖 Fiş tipi, ETTN, kategoriler ve tutarlar otomatik tespit ediliyor...
                  </p>
                </div>
              )}
              
              {/* Upload Results */}
              {uploadResults.length > 0 && (
                <div className="mt-4 p-3 bg-slate-50 border border-slate-200 rounded-lg">
                  <h4 className="text-sm font-medium text-slate-700 mb-2">Yükleme Sonuçları:</h4>
                  <div className="space-y-1 max-h-32 overflow-y-auto">
                    {uploadResults.map((result, index) => (
                      <div key={index} className={`text-xs flex items-center gap-2 ${result.success ? 'text-green-600' : 'text-red-600'}`}>
                        <span>{result.success ? '✓' : '✗'}</span>
                        <span className="flex-1">{result.file}</span>
                        {!result.success && result.error && (
                          <span className="text-xs text-red-500">({result.error})</span>
                        )}
                      </div>
                    ))}
                  </div>
                </div>
              )}
              
              <Button
                data-testid="confirm-upload-btn"
                onClick={uploadExpense}
                disabled={isUploading || !selectedFile}
                className="w-full"
              >
                {isUploading 
                  ? `Yükleniyor... (${uploadProgress.current}/${uploadProgress.total})` 
                  : `Yükle ve İşle${Array.isArray(selectedFile) && selectedFile.length > 1 ? ` (${selectedFile.length} dosya)` : ''}`
                }
              </Button>
            </div>
          </DialogContent>
        </Dialog>
      </div>

      {/* Bulk Actions */}
      {expenses.filter(e => !e.sap_transferred).length > 0 && (
        <div className="mb-4 p-4 bg-slate-50 border border-slate-200 rounded-xl flex items-center justify-between">
          <div className="flex items-center gap-3">
            <input
              type="checkbox"
              checked={selectedExpenseIds.length === expenses.filter(e => !e.sap_transferred).length && selectedExpenseIds.length > 0}
              onChange={toggleSelectAll}
              className="w-4 h-4 text-indigo-600 rounded"
            />
            <span className="text-sm font-medium text-slate-700">
              {selectedExpenseIds.length > 0 ? `${selectedExpenseIds.length} fatura seçildi` : 'Tümünü Seç'}
            </span>
          </div>
          {selectedExpenseIds.length > 0 && (
            <span className="text-sm text-slate-600">
              Toplam: {expenses.filter(e => selectedExpenseIds.includes(e.id)).reduce((sum, e) => sum + (e.totals?.gross || 0), 0).toFixed(2)} TRY
            </span>
          )}
        </div>
      )}

      {/* Expense List */}
      <div className="space-y-3">
        {expenses.length === 0 ? (
          <div className="text-center py-12 text-slate-400">
            <FileText className="w-12 h-12 mx-auto mb-3 opacity-50" />
            <p>Henüz fatura bulunmuyor</p>
          </div>
        ) : (
          expenses.map((expense) => (
            <div
              key={expense.id}
              className="p-4 bg-white border border-slate-200 rounded-xl hover:shadow-md transition-shadow"
              data-testid="expense-item"
            >
              <div className="flex items-start gap-3">
                {/* Checkbox */}
                {!expense.sap_transferred && (
                  <input
                    type="checkbox"
                    checked={selectedExpenseIds.includes(expense.id)}
                    onChange={(e) => {
                      e.stopPropagation();
                      toggleExpenseSelection(expense.id);
                    }}
                    className="mt-1 w-5 h-5 text-indigo-600 rounded cursor-pointer"
                  />
                )}
                {expense.sap_transferred && (
                  <div className="w-5 h-5 mt-1"></div>
                )}
                
                {/* Expense Info */}
                <div className="flex-1 cursor-pointer" onClick={() => openExpenseDetail(expense)}>
                  <div className="flex items-start justify-between">
                    <div className="flex-1">
                  <div className="flex items-center gap-3 mb-2 flex-wrap">
                    {/* Processing durumunda animasyonlu icon */}
                    {expense.status === 'processing' ? (
                      <div className="relative">
                        <FileText className="w-5 h-5 text-blue-600 animate-pulse" />
                        <div className="absolute -top-1 -right-1 w-2 h-2 bg-blue-600 rounded-full animate-ping"></div>
                      </div>
                    ) : (
                      <FileText className="w-5 h-5 text-indigo-600" />
                    )}
                    
                    {/* Processing durumunda placeholder metin */}
                    <h3 className="font-semibold text-slate-900">
                      {expense.status === 'processing' ? (
                        <span className="text-blue-600">🤖 AI İşliyor...</span>
                      ) : (
                        expense.vendor || 'Bilinmeyen Firma'
                      )}
                    </h3>
                    
                    {getStatusBadge(expense.status)}
                    {expense.sap_transferred && (
                      <Badge className="bg-green-500 gap-1">
                        <Send className="w-3 h-3" />
                        SAP'ye Aktarıldı
                      </Badge>
                    )}
                  </div>
                  <div className="text-sm text-slate-600 space-y-1">
                    {expense.status === 'processing' ? (
                      <>
                        <p className="text-blue-500 italic">⏳ Fatura bilgileri analiz ediliyor...</p>
                        <p className="text-slate-400">AI şu anda faturanızı okuyor ve kategorilendiriyor</p>
                      </>
                    ) : (
                      <>
                        <p>Fatura No: <span className="font-medium">{expense.invoice_no || 'N/A'}</span></p>
                        <p>Toplam: <span className="font-medium text-indigo-600">{expense.totals?.gross?.toFixed(2) || '0.00'} {expense.currency}</span></p>
                        <p>Dosya: <span className="font-medium">{expense.filename}</span></p>
                        {expense.oracle_id && (
                          <p>Oracle ID: <span className="font-medium">{expense.oracle_id}</span></p>
                        )}
                      </>
                    )}
                  </div>
                </div>
                  <div className="text-xs text-slate-400">
                    {new Date(expense.created_at).toLocaleDateString('tr-TR')}
                  </div>
                </div>
              </div>
            </div>
            </div>
          ))
        )}
      </div>

      {/* Expense Detail Dialog */}
      <Dialog open={showDetailDialog} onOpenChange={setShowDetailDialog}>
        <DialogContent className="max-w-2xl max-h-[90vh] overflow-y-auto">
          <DialogHeader>
            <DialogTitle className="flex items-center justify-between">
              <div className="flex items-center gap-3">
                <FileText className="w-5 h-5 text-indigo-600" />
                Fatura Detayı
              </div>
              <div className="flex items-center gap-2">
                {!isEditMode ? (
                  <>
                    <Button
                      variant="outline"
                      size="sm"
                      onClick={handleEditExpense}
                      disabled={selectedExpense?.sap_transferred}
                      className="gap-2"
                    >
                      <Edit className="w-4 h-4" />
                      Düzenle
                    </Button>
                    <Button
                      variant="destructive"
                      size="sm"
                      onClick={handleDeleteExpense}
                      disabled={selectedExpense?.sap_transferred}
                      className="gap-2"
                    >
                      <X className="w-4 h-4" />
                      Sil
                    </Button>
                  </>
                ) : (
                  <>
                    <Button
                      variant="outline"
                      size="sm"
                      onClick={handleCancelEdit}
                      className="gap-2"
                    >
                      <X className="w-4 h-4" />
                      İptal
                    </Button>
                    <Button
                      size="sm"
                      onClick={handleSaveExpense}
                      className="gap-2 bg-green-600 hover:bg-green-700"
                    >
                      <Save className="w-4 h-4" />
                      Kaydet
                    </Button>
                  </>
                )}
              </div>
            </DialogTitle>
            {selectedExpense?.sap_transferred && !isEditMode && (
              <p className="text-xs text-amber-600 mt-2">
                ⚠️ Bu fatura SAP'ye gönderildiği için düzenlenemez
              </p>
            )}
            <DialogDescription>
              Fatura bilgilerini görüntüleyin ve düzenleyin
            </DialogDescription>
          </DialogHeader>
          
          {selectedExpense && (
            <div className="space-y-6">
              {/* Fatura Resmi */}
              {loadingDetails && (
                <div className="text-center py-8">
                  <div className="inline-block animate-spin rounded-full h-8 w-8 border-b-2 border-indigo-600"></div>
                  <p className="mt-3 text-sm text-slate-600">Fatura detayları yükleniyor...</p>
                </div>
              )}
              
              {expenseDetails?.image_base64 && (
                <div>
                  <Label className="text-lg font-semibold text-slate-900 mb-3 block">Fatura Görseli</Label>
                  <div 
                    className="border rounded-lg overflow-hidden bg-slate-50 relative group cursor-zoom-in"
                    onClick={() => setShowImageLightbox(true)}
                  >
                    <img 
                      src={`data:image/jpeg;base64,${expenseDetails.image_base64}`}
                      alt="Fatura"
                      className="w-full h-auto max-h-96 object-contain"
                    />
                    <div className="absolute inset-0 bg-black bg-opacity-0 group-hover:bg-opacity-30 transition-all flex items-center justify-center">
                      <ZoomIn className="w-8 h-8 text-white opacity-0 group-hover:opacity-100 transition-opacity" />
                    </div>
                  </div>
                </div>
              )}
              
              {/* Fiş Tipi ve ETTN Bilgisi */}
              <div className="bg-gradient-to-r from-indigo-50 to-purple-50 p-4 rounded-lg border border-indigo-200">
                <div className="space-y-3">
                  {/* Fiş Tipi */}
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-3">
                      <FileText className="w-5 h-5 text-indigo-600" />
                      <div>
                        <Label className="text-sm font-semibold text-slate-900">Fiş Tipi</Label>
                        <p className="text-xs text-slate-600">AI tarafından otomatik tespit edildi</p>
                      </div>
                    </div>
                    <div>
                      {selectedExpense.receipt_type === 'bilgi' ? (
                        <Badge className="bg-blue-500 gap-1 text-white">
                          <FileText className="w-3 h-3" />
                          Bilgi Fişi
                        </Badge>
                      ) : (
                        <Badge className="bg-amber-500 gap-1 text-white">
                          <FileText className="w-3 h-3" />
                          Kasa Fişi
                        </Badge>
                      )}
                    </div>
                  </div>
                  
                  {/* ETTN (Sadece Bilgi Fişi için) */}
                  {selectedExpense.receipt_type === 'bilgi' && (
                    <div className="pt-3 border-t border-indigo-200">
                      <div className="flex items-start gap-3">
                        <div className="mt-1">
                          <div className="w-8 h-8 rounded-full bg-indigo-100 flex items-center justify-center">
                            <span className="text-indigo-600 font-bold text-xs">ID</span>
                          </div>
                        </div>
                        <div className="flex-1">
                          <Label className="text-sm font-semibold text-slate-900 mb-1 block">
                            ETTN (Elektronik Transfer Takip No)
                          </Label>
                          {selectedExpense.ettn ? (
                            <div className="bg-white p-3 rounded border border-indigo-200">
                              <p className="text-xs font-mono text-slate-800 break-all select-all">
                                {selectedExpense.ettn}
                              </p>
                              <p className="text-xs text-green-600 mt-2 flex items-center gap-1">
                                <CheckCircle className="w-3 h-3" />
                                e-Arşiv/e-Fatura ile eşleştirilebilir
                              </p>
                            </div>
                          ) : (
                            <div className="bg-amber-50 p-3 rounded border border-amber-200">
                              <p className="text-xs text-amber-700 flex items-center gap-1">
                                <XCircle className="w-3 h-3" />
                                ETTN bulunamadı. Manuel girilmesi gerekebilir.
                              </p>
                            </div>
                          )}
                        </div>
                      </div>
                    </div>
                  )}
                  
                  {/* Kasa Fişi için bilgilendirme */}
                  {selectedExpense.receipt_type === 'kasa' && (
                    <div className="pt-3 border-t border-indigo-200">
                      <p className="text-xs text-slate-600 italic flex items-center gap-2">
                        <span className="w-1 h-1 rounded-full bg-slate-400"></span>
                        Kasa fişleri için ETTN bilgisi bulunmaz. Bu fiş beyan edilecek fiş kategorisindedir.
                      </p>
                    </div>
                  )}
                </div>
              </div>
              
              {/* Kategoriler */}
              {expenseDetails?.categories && expenseDetails.categories.length > 0 && (
                <div>
                  <Label className="text-lg font-semibold text-slate-900 mb-3 block">Kategoriler</Label>
                  <div className="flex flex-wrap gap-2">
                    {expenseDetails.categories.map((category, idx) => (
                      <Badge key={idx} variant="secondary" className="bg-indigo-100 text-indigo-700">
                        {category}
                      </Badge>
                    ))}
                  </div>
                </div>
              )}
              
              {/* SAP Aktarım Durumu */}
              <div className="bg-slate-50 p-4 rounded-lg border">
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-3">
                    <Send className="w-5 h-5 text-indigo-600" />
                    <div>
                      <Label className="text-sm font-semibold text-slate-900">SAP Aktarım Durumu</Label>
                      <p className="text-xs text-slate-600">Faturanın SAP sistemine aktarım durumu</p>
                    </div>
                  </div>
                  <div>
                    {selectedExpense.sap_transferred ? (
                      <Badge className="bg-green-500 gap-1">
                        <Send className="w-3 h-3" />
                        Aktarıldı
                      </Badge>
                    ) : (
                      <Badge variant="secondary" className="bg-gray-200 text-gray-700 gap-1">
                        <Clock className="w-3 h-3" />
                        Bekliyor
                      </Badge>
                    )}
                  </div>
                </div>
              </div>
              
              {/* Temel Bilgiler */}
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <Label className="text-sm font-medium text-slate-700">Firma</Label>
                  <p className="text-lg font-semibold text-slate-900">{selectedExpense.vendor || 'Bilinmeyen'}</p>
                </div>
                <div>
                  <Label className="text-sm font-medium text-slate-700">Durum</Label>
                  <div className="mt-1">{getStatusBadge(selectedExpense.status)}</div>
                </div>
                <div>
                  <Label className="text-sm font-medium text-slate-700">Fatura No</Label>
                  <p className="text-slate-900">{selectedExpense.invoice_no || 'N/A'}</p>
                </div>
                <div>
                  <Label className="text-sm font-medium text-slate-700">Tarih</Label>
                  <p className="text-slate-900">{selectedExpense.date || 'N/A'}</p>
                </div>
                <div>
                  <Label className="text-sm font-medium text-slate-700">Para Birimi</Label>
                  <p className="text-slate-900">{selectedExpense.currency || 'TRY'}</p>
                </div>
                <div>
                  <Label className="text-sm font-medium text-slate-700">Dosya</Label>
                  <p className="text-slate-900 text-sm">{selectedExpense.filename || 'N/A'}</p>
                </div>
              </div>

              {/* Fatura Kalemleri */}
              {(isEditMode ? editedExpense : selectedExpense).items && (isEditMode ? editedExpense : selectedExpense).items.length > 0 && (
                <div>
                  <Label className="text-lg font-semibold text-slate-900 mb-3 block">Fatura Kalemleri</Label>
                  <div className="space-y-3">
                    {(isEditMode ? editedExpense : selectedExpense).items.map((item, index) => (
                      <div key={index} className={`p-4 rounded-lg border ${isEditMode ? 'bg-blue-50 border-blue-200' : 'bg-slate-50'}`}>
                        <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
                          <div>
                            <Label className="text-xs text-slate-600">Açıklama</Label>
                            {isEditMode ? (
                              <Input
                                value={item.desc || ''}
                                onChange={(e) => updateExpenseItem(index, 'desc', e.target.value)}
                                className="mt-1"
                              />
                            ) : (
                              <p className="font-medium">{item.desc || 'N/A'}</p>
                            )}
                          </div>
                          <div>
                            <Label className="text-xs text-slate-600">Adet/Miktar</Label>
                            {isEditMode ? (
                              <Input
                                type="number"
                                step="0.01"
                                value={item.quantity || item.qty || 1}
                                onChange={(e) => updateExpenseItem(index, 'quantity', e.target.value)}
                                className="mt-1"
                              />
                            ) : (
                              <p>{item.quantity || item.qty || 1}</p>
                            )}
                          </div>
                          <div>
                            <Label className="text-xs text-slate-600">Birim Fiyat</Label>
                            {isEditMode ? (
                              <Input
                                type="number"
                                step="0.01"
                                value={item.unit_price || 0}
                                onChange={(e) => updateExpenseItem(index, 'unit_price', e.target.value)}
                                className="mt-1"
                              />
                            ) : (
                              <p>{item.unit_price?.toFixed(2) || '0.00'} {(isEditMode ? editedExpense : selectedExpense).currency}</p>
                            )}
                          </div>
                          <div>
                            <Label className="text-xs text-slate-600">KDV %</Label>
                            {isEditMode ? (
                              <Input
                                type="number"
                                step="1"
                                value={item.vat_rate || 18}
                                onChange={(e) => updateExpenseItem(index, 'vat_rate', e.target.value)}
                                className="mt-1"
                              />
                            ) : (
                              <p>{item.vat_rate || 18}%</p>
                            )}
                          </div>
                        </div>
                        <div className="mt-2 pt-2 border-t border-slate-200">
                          <div className="flex justify-between">
                            <span className="text-sm text-slate-600">Kategori:</span>
                            {isEditMode ? (
                              <Input
                                value={item.category || 'Diğer'}
                                onChange={(e) => updateExpenseItem(index, 'category', e.target.value)}
                                className="w-40"
                              />
                            ) : (
                              <span className="text-sm font-medium text-indigo-600">{item.category || 'Diğer'}</span>
                            )}
                          </div>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Toplam Bilgiler */}
              {(isEditMode ? editedExpense : selectedExpense).totals && (
                <div className={`p-4 rounded-lg ${isEditMode ? 'bg-green-50 border-2 border-green-200' : 'bg-indigo-50'}`}>
                  <Label className="text-lg font-semibold text-slate-900 mb-3 block">
                    Toplam Bilgiler {isEditMode && <span className="text-sm text-green-600">(Otomatik Hesaplanıyor)</span>}
                  </Label>
                  <div className="grid grid-cols-3 gap-4">
                    <div className="text-center">
                      <p className="text-sm text-slate-600">Net Tutar</p>
                      <p className="text-lg font-semibold text-slate-900">
                        {(isEditMode ? editedExpense : selectedExpense).totals.net?.toFixed(2) || '0.00'} {(isEditMode ? editedExpense : selectedExpense).currency}
                      </p>
                    </div>
                    <div className="text-center">
                      <p className="text-sm text-slate-600">KDV</p>
                      <p className="text-lg font-semibold text-slate-900">
                        {(isEditMode ? editedExpense : selectedExpense).totals.vat?.toFixed(2) || '0.00'} {(isEditMode ? editedExpense : selectedExpense).currency}
                      </p>
                    </div>
                    <div className="text-center">
                      <p className="text-sm text-slate-600">Genel Toplam</p>
                      <p className={`text-xl font-bold ${isEditMode ? 'text-green-600' : 'text-indigo-600'}`}>
                        {(isEditMode ? editedExpense : selectedExpense).totals.gross?.toFixed(2) || '0.00'} {(isEditMode ? editedExpense : selectedExpense).currency}
                      </p>
                    </div>
                  </div>
                </div>
              )}

              {/* Action Buttons */}
              <div className="flex gap-3 pt-4 border-t">
                {!isEditMode ? (
                  <>
                    <Button
                      variant="outline" 
                      className="flex-1"
                      onClick={() => setShowDetailDialog(false)}
                    >
                      <X className="w-4 h-4 mr-2" />
                      Kapat
                    </Button>
                    <Button 
                      className="flex-1"
                      onClick={handleEditExpense}
                      disabled={selectedExpense?.sap_transferred}
                    >
                      <Edit className="w-4 h-4 mr-2" />
                      Düzenle
                    </Button>
                  </>
                ) : (
                  <>
                    <Button
                      variant="outline"
                      className="flex-1"
                      onClick={handleCancelEdit}
                    >
                      <X className="w-4 h-4 mr-2" />
                      İptal
                    </Button>
                    <Button 
                      className="flex-1 bg-green-600 hover:bg-green-700"
                      onClick={handleSaveExpense}
                    >
                      <Save className="w-4 h-4 mr-2" />
                      Kaydet
                    </Button>
                  </>
                )}
              </div>
            </div>
          )}
        </DialogContent>
      </Dialog>

      {/* Image Lightbox */}
      {showImageLightbox && expenseDetails?.image_base64 && (
        <div 
          className="fixed inset-0 z-50 bg-black bg-opacity-90 flex items-center justify-center p-4"
          onClick={() => setShowImageLightbox(false)}
        >
          <button
            onClick={() => setShowImageLightbox(false)}
            className="absolute top-4 right-4 text-white hover:text-gray-300 transition-colors"
          >
            <X className="w-8 h-8" />
          </button>
          <img 
            src={`data:image/jpeg;base64,${expenseDetails.image_base64}`}
            alt="Fatura - Tam Boyut"
            className="max-w-full max-h-full object-contain"
            onClick={(e) => e.stopPropagation()}
          />
        </div>
      )}
    </div>
  );
};

export default ExpenseList;
