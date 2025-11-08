import React, { useState, useEffect } from 'react';
import axios from 'axios';
import { Button } from './ui/button';
import { Input } from './ui/input';
import { Label } from './ui/label';
import { Textarea } from './ui/textarea';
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
import { CheckCircle, XCircle, Clock, Send } from 'lucide-react';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = BACKEND_URL; // Already contains /api

const ApprovalQueue = ({ user }) => {
  const [approvals, setApprovals] = useState([]);
  const [expenses, setExpenses] = useState({});
  const [selectedExpense, setSelectedExpense] = useState(null);
  const [approverEmail, setApproverEmail] = useState('');
  const [comments, setComments] = useState('');
  const [showRequestDialog, setShowRequestDialog] = useState(false);
  const [showApprovalDialog, setShowApprovalDialog] = useState(false);
  const [currentApproval, setCurrentApproval] = useState(null);

  useEffect(() => {
    loadApprovals();
    loadExpenses();
  }, []);

  const loadApprovals = async () => {
    try {
      const response = await axios.get(`${API}/approvals`, { withCredentials: true });
      setApprovals(response.data);
    } catch (error) {
      console.error('Failed to load approvals:', error);
    }
  };

  const loadExpenses = async () => {
    try {
      const response = await axios.get(`${API}/expenses`, { withCredentials: true });
      const expenseMap = {};
      response.data.forEach(exp => {
        expenseMap[exp.id] = exp;
      });
      setExpenses(expenseMap);
    } catch (error) {
      console.error('Failed to load expenses:', error);
    }
  };

  const requestApproval = async () => {
    if (!selectedExpense || !approverEmail) {
      toast.error('Lütfen tüm alanları doldurun');
      return;
    }

    try {
      const formData = new FormData();
      formData.append('expense_id', selectedExpense);
      formData.append('approver_email', approverEmail);

      await axios.post(`${API}/approvals/request`, formData, { withCredentials: true });
      toast.success('Onay talebi gönderildi');
      setShowRequestDialog(false);
      setSelectedExpense(null);
      setApproverEmail('');
      loadApprovals();
    } catch (error) {
      console.error('Failed to request approval:', error);
      toast.error('Onay talebi gönderilemedi');
    }
  };

  const handleApprove = async () => {
    if (!currentApproval) return;

    try {
      const formData = new FormData();
      if (comments) {
        formData.append('comments', comments);
      }

      await axios.post(`${API}/approvals/${currentApproval.id}/approve`, formData, {
        withCredentials: true
      });
      toast.success('Fatura onaylandı');
      setShowApprovalDialog(false);
      setCurrentApproval(null);
      setComments('');
      loadApprovals();
    } catch (error) {
      console.error('Failed to approve:', error);
      toast.error('Onaylama başarısız');
    }
  };

  const handleReject = async () => {
    if (!currentApproval) return;

    try {
      const formData = new FormData();
      if (comments) {
        formData.append('comments', comments);
      }

      await axios.post(`${API}/approvals/${currentApproval.id}/reject`, formData, {
        withCredentials: true
      });
      toast.success('Fatura reddedildi');
      setShowApprovalDialog(false);
      setCurrentApproval(null);
      setComments('');
      loadApprovals();
    } catch (error) {
      console.error('Failed to reject:', error);
      toast.error('Reddetme başarısız');
    }
  };

  const openApprovalDialog = (approval) => {
    setCurrentApproval(approval);
    setShowApprovalDialog(true);
  };

  const getStatusBadge = (status) => {
    switch (status) {
      case 'approved':
        return <Badge className="bg-green-500" data-testid="approval-status-approved"><CheckCircle className="w-3 h-3 mr-1" />Onaylandı</Badge>;
      case 'rejected':
        return <Badge className="bg-red-500" data-testid="approval-status-rejected"><XCircle className="w-3 h-3 mr-1" />Reddedildi</Badge>;
      default:
        return <Badge className="bg-amber-500" data-testid="approval-status-pending"><Clock className="w-3 h-3 mr-1" />Bekliyor</Badge>;
    }
  };

  const pendingExpenses = Object.values(expenses).filter(exp => exp.status === 'pending');
  const myPendingApprovals = approvals.filter(
    app => app.approver_id === user.id && app.status === 'pending'
  );

  return (
    <div data-testid="approval-queue">
      {/* Header */}
      <div className="flex items-center justify-between mb-6">
        <h2 className="text-2xl font-bold text-slate-900">Onaylar</h2>
        <Dialog open={showRequestDialog} onOpenChange={setShowRequestDialog}>
          <DialogTrigger asChild>
            <Button data-testid="request-approval-btn" className="gap-2">
              <Send className="w-4 h-4" />
              Onay İste
            </Button>
          </DialogTrigger>
          <DialogContent>
            <DialogHeader>
              <DialogTitle>Onay Talebi Gönder</DialogTitle>
              <DialogDescription>
                Bekleyen bir fatura için onay talebi gönderin.
              </DialogDescription>
            </DialogHeader>
            <div className="space-y-4 mt-4">
              <div>
                <Label htmlFor="expense">Fatura</Label>
                <select
                  id="expense"
                  data-testid="select-expense"
                  className="w-full mt-2 px-3 py-2 border border-slate-300 rounded-md"
                  value={selectedExpense || ''}
                  onChange={(e) => setSelectedExpense(e.target.value)}
                >
                  <option value="">Fatura seçin</option>
                  {pendingExpenses.map((exp) => (
                    <option key={exp.id} value={exp.id}>
                      {exp.invoice_no} - {exp.vendor} ({exp.totals?.gross?.toFixed(2)} {exp.currency})
                    </option>
                  ))}
                </select>
              </div>
              
              <div>
                <Label htmlFor="approver-email">Onaylayıcı Email</Label>
                <Input
                  id="approver-email"
                  data-testid="approver-email-input"
                  type="email"
                  placeholder="ornek@email.com"
                  value={approverEmail}
                  onChange={(e) => setApproverEmail(e.target.value)}
                  className="mt-2"
                />
              </div>
              
              <Button
                data-testid="confirm-request-btn"
                onClick={requestApproval}
                disabled={!selectedExpense || !approverEmail}
                className="w-full"
              >
                Onay İste
              </Button>
            </div>
          </DialogContent>
        </Dialog>
      </div>

      {/* Pending Approvals for Me */}
      {myPendingApprovals.length > 0 && (
        <div className="mb-8">
          <h3 className="text-lg font-semibold text-slate-900 mb-3">Benden Beklenen Onaylar</h3>
          <div className="space-y-3">
            {myPendingApprovals.map((approval) => {
              const expense = expenses[approval.expense_id];
              if (!expense) return null;
              
              return (
                <div
                  key={approval.id}
                  className="p-4 bg-amber-50 border border-amber-200 rounded-xl"
                  data-testid="pending-approval-item"
                >
                  <div className="flex items-start justify-between">
                    <div className="flex-1">
                      <h4 className="font-semibold text-slate-900 mb-2">
                        {expense.vendor || 'Bilinmeyen Firma'}
                      </h4>
                      <div className="text-sm text-slate-600 space-y-1">
                        <p>Fatura No: <span className="font-medium">{expense.invoice_no}</span></p>
                        <p>Tutar: <span className="font-medium text-amber-600">{expense.totals?.gross?.toFixed(2)} {expense.currency}</span></p>
                      </div>
                    </div>
                    <div className="flex gap-2">
                      <Button
                        data-testid="review-approval-btn"
                        size="sm"
                        onClick={() => openApprovalDialog(approval)}
                        className="bg-indigo-600 hover:bg-indigo-700"
                      >
                        İncele
                      </Button>
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      )}

      {/* All Approvals */}
      <div>
        <h3 className="text-lg font-semibold text-slate-900 mb-3">Tüm Onaylar</h3>
        <div className="space-y-3">
          {approvals.length === 0 ? (
            <div className="text-center py-12 text-slate-400">
              <Clock className="w-12 h-12 mx-auto mb-3 opacity-50" />
              <p>Henüz onay bulunmuyor</p>
            </div>
          ) : (
            approvals.map((approval) => {
              const expense = expenses[approval.expense_id];
              if (!expense) return null;
              
              return (
                <div
                  key={approval.id}
                  className="p-4 bg-white border border-slate-200 rounded-xl hover:shadow-md transition-shadow"
                  data-testid="approval-item"
                >
                  <div className="flex items-start justify-between">
                    <div className="flex-1">
                      <div className="flex items-center gap-3 mb-2">
                        <h4 className="font-semibold text-slate-900">
                          {expense.vendor || 'Bilinmeyen Firma'}
                        </h4>
                        {getStatusBadge(approval.status)}
                      </div>
                      <div className="text-sm text-slate-600 space-y-1">
                        <p>Fatura No: <span className="font-medium">{expense.invoice_no}</span></p>
                        <p>Tutar: <span className="font-medium text-indigo-600">{expense.totals?.gross?.toFixed(2)} {expense.currency}</span></p>
                        {approval.comments && (
                          <p className="text-slate-500 italic">Yorum: {approval.comments}</p>
                        )}
                      </div>
                    </div>
                    <div className="text-xs text-slate-400">
                      {new Date(approval.created_at).toLocaleDateString('tr-TR')}
                    </div>
                  </div>
                </div>
              );
            })
          )}
        </div>
      </div>

      {/* Approval Dialog */}
      <Dialog open={showApprovalDialog} onOpenChange={setShowApprovalDialog}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Fatura Onayı</DialogTitle>
            <DialogDescription>
              Faturayı inceleyin ve onaylayın veya reddedin.
            </DialogDescription>
          </DialogHeader>
          {currentApproval && expenses[currentApproval.expense_id] && (
            <div className="space-y-4 mt-4">
              <div className="p-4 bg-slate-50 rounded-lg">
                <h4 className="font-semibold mb-2">Fatura Detayları</h4>
                <div className="text-sm space-y-1">
                  <p>Firma: <span className="font-medium">{expenses[currentApproval.expense_id].vendor}</span></p>
                  <p>Fatura No: <span className="font-medium">{expenses[currentApproval.expense_id].invoice_no}</span></p>
                  <p>Tutar: <span className="font-medium text-indigo-600">{expenses[currentApproval.expense_id].totals?.gross?.toFixed(2)} {expenses[currentApproval.expense_id].currency}</span></p>
                </div>
              </div>
              
              <div>
                <Label htmlFor="comments">Yorum (Opsiyonel)</Label>
                <Textarea
                  id="comments"
                  data-testid="approval-comments"
                  placeholder="Yorumunuzu yazın..."
                  value={comments}
                  onChange={(e) => setComments(e.target.value)}
                  className="mt-2"
                  rows={3}
                />
              </div>
              
              <div className="flex gap-2">
                <Button
                  data-testid="approve-btn"
                  onClick={handleApprove}
                  className="flex-1 bg-green-600 hover:bg-green-700 gap-2"
                >
                  <CheckCircle className="w-4 h-4" />
                  Onayla
                </Button>
                <Button
                  data-testid="reject-btn"
                  onClick={handleReject}
                  variant="destructive"
                  className="flex-1 gap-2"
                >
                  <XCircle className="w-4 h-4" />
                  Reddet
                </Button>
              </div>
            </div>
          )}
        </DialogContent>
      </Dialog>
    </div>
  );
};

export default ApprovalQueue;
