import React, { useState, useEffect, useRef } from 'react';
import axios from 'axios';
import { Button } from './ui/button';
import { Input } from './ui/input';
import { Send, Mic, MicOff, Volume2, Upload, Camera } from 'lucide-react';
import { toast } from 'sonner';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = BACKEND_URL; // Already contains /api

const ChatBot = ({ user }) => {
  const [messages, setMessages] = useState([]);
  const [inputText, setInputText] = useState('');
  const [isRecording, setIsRecording] = useState(false);
  const [isLoading, setIsLoading] = useState(false);
  const [sessionId] = useState(() => `session_${Date.now()}`);
  const [selectedFile, setSelectedFile] = useState(null);
  const [description, setDescription] = useState('');
  const messagesEndRef = useRef(null);
  const mediaRecorderRef = useRef(null);
  const audioChunksRef = useRef([]);
  const fileInputRef = useRef(null);

  useEffect(() => {
    loadChatHistory();
  }, []);

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  const loadChatHistory = async () => {
    try {
      const response = await axios.get(`${API}/chat/history`, {
        params: { session_id: sessionId },
        withCredentials: true
      });
      setMessages(response.data);
    } catch (error) {
      console.error('Failed to load chat history:', error);
    }
  };

  const sendMessage = async (text) => {
    if (!text.trim()) return;

    // Add user message immediately
    const userMessage = {
      role: 'user',
      content: text,
      created_at: new Date().toISOString()
    };
    setMessages(prev => [...prev, userMessage]);
    setInputText('');
    setIsLoading(true);

    try {
      const formData = new FormData();
      formData.append('message', text);
      formData.append('session_id', sessionId);

      const response = await axios.post(`${API}/chat/message`, formData, {
        withCredentials: true
      });

      // Add assistant response
      const assistantMessage = {
        role: 'assistant',
        content: response.data.response,
        created_at: new Date().toISOString()
      };
      setMessages(prev => [...prev, assistantMessage]);
    } catch (error) {
      console.error('Failed to send message:', error);
      toast.error('Mesaj gönderilemedi');
    } finally {
      setIsLoading(false);
    }
  };

  const startRecording = async () => {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const mediaRecorder = new MediaRecorder(stream);
      mediaRecorderRef.current = mediaRecorder;
      audioChunksRef.current = [];

      mediaRecorder.ondataavailable = (event) => {
        audioChunksRef.current.push(event.data);
      };

      mediaRecorder.onstop = async () => {
        const audioBlob = new Blob(audioChunksRef.current, { type: 'audio/webm' });
        await transcribeAudio(audioBlob);
        stream.getTracks().forEach(track => track.stop());
      };

      mediaRecorder.start();
      setIsRecording(true);
      toast.info('Ses kaydı başlatıldı');
    } catch (error) {
      console.error('Failed to start recording:', error);
      toast.error('Mikrofon erişimi reddedildi');
    }
  };

  const stopRecording = () => {
    if (mediaRecorderRef.current && isRecording) {
      mediaRecorderRef.current.stop();
      setIsRecording(false);
    }
  };

  const transcribeAudio = async (audioBlob) => {
    setIsLoading(true);
    try {
      const formData = new FormData();
      formData.append('audio', audioBlob, 'recording.webm');

      const response = await axios.post(`${API}/voice/transcribe`, formData, {
        withCredentials: true,
        headers: { 'Content-Type': 'multipart/form-data' }
      });

      const transcribedText = response.data.text;
      setInputText(transcribedText);
      toast.success('Ses metne dönüştürüldü');
      
      // Auto-send the transcribed message
      await sendMessage(transcribedText);
    } catch (error) {
      console.error('Transcription failed:', error);
      toast.error('Ses dönüştürme başarısız');
    } finally {
      setIsLoading(false);
    }
  };

  const playTextToSpeech = async (text) => {
    try {
      const formData = new FormData();
      formData.append('text', text);

      const response = await axios.post(`${API}/voice/speak`, formData, {
        withCredentials: true,
        responseType: 'blob'
      });

      const audioUrl = URL.createObjectURL(response.data);
      const audio = new Audio(audioUrl);
      audio.play();
      toast.success('Sesli oynatılıyor');
    } catch (error) {
      console.error('TTS failed:', error);
      toast.error('Sesli oynatma başarısız');
    }
  };

  return (
    <div className="flex flex-col h-[600px]" data-testid="chatbot">
      {/* Messages */}
      <div className="flex-1 overflow-y-auto space-y-4 mb-4 pr-2">
        {messages.length === 0 && (
          <div className="text-center text-slate-400 mt-12">
            <p className="text-lg mb-2">Merhaba, {user.name}! 👋</p>
            <p className="text-sm">Size nasıl yardımcı olabilirim?</p>
          </div>
        )}
        
        {messages.map((msg, idx) => (
          <div
            key={idx}
            className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'} animate-fade-in`}
            data-testid={`chat-message-${msg.role}`}
          >
            <div
              className={`max-w-[80%] rounded-2xl px-4 py-3 ${
                msg.role === 'user'
                  ? 'bg-indigo-600 text-white'
                  : 'bg-slate-100 text-slate-900'
              }`}
            >
              <p className="text-sm whitespace-pre-wrap">{msg.content}</p>
              {msg.role === 'assistant' && (
                <Button
                  data-testid="play-tts-btn"
                  size="sm"
                  variant="ghost"
                  className="mt-2 h-7 px-2 text-xs"
                  onClick={() => playTextToSpeech(msg.content)}
                >
                  <Volume2 className="w-3 h-3 mr-1" />
                  Sesli Dinle
                </Button>
              )}
            </div>
          </div>
        ))}
        
        {isLoading && (
          <div className="flex justify-start animate-fade-in">
            <div className="bg-slate-100 rounded-2xl px-4 py-3">
              <div className="flex gap-1">
                <div className="w-2 h-2 bg-slate-400 rounded-full animate-bounce" style={{animationDelay: '0s'}}></div>
                <div className="w-2 h-2 bg-slate-400 rounded-full animate-bounce" style={{animationDelay: '0.2s'}}></div>
                <div className="w-2 h-2 bg-slate-400 rounded-full animate-bounce" style={{animationDelay: '0.4s'}}></div>
              </div>
            </div>
          </div>
        )}
        
        <div ref={messagesEndRef} />
      </div>

      {/* Input */}
      <div className="border-t border-slate-200 pt-4">
        {/* Selected File Preview */}
        {selectedFile && (
          <div className="mb-3 p-3 bg-indigo-50 rounded-lg flex items-center justify-between">
            <div className="flex items-center gap-2">
              <Upload className="w-4 h-4 text-indigo-600" />
              <span className="text-sm text-indigo-900 font-medium">{selectedFile.name}</span>
              <span className="text-xs text-indigo-600">({(selectedFile.size / 1024).toFixed(1)} KB)</span>
            </div>
            <Button
              size="sm"
              variant="ghost"
              onClick={() => setSelectedFile(null)}
              className="h-6 px-2 text-indigo-600 hover:text-indigo-800"
            >
              Kaldir
            </Button>
          </div>
        )}
        
        {/* Message Input with Actions */}
        <div className="flex gap-2">
          <input
            ref={fileInputRef}
            type="file"
            accept="image/*"
            className="hidden"
            onChange={(e) => {
              const file = e.target.files?.[0];
              if (file) {
                setSelectedFile(file);
                toast.success(`Fatura secildi: ${file.name}`);
              }
            }}
          />
          
          <Button
            data-testid="upload-file-btn"
            size="icon"
            variant="outline"
            onClick={() => fileInputRef.current?.click()}
            disabled={isLoading}
            title="Dosya yukle"
          >
            <Upload className="w-4 h-4" />
          </Button>
          
          <Button
            data-testid="camera-btn"
            size="icon"
            variant="outline"
            onClick={() => toast.info('Kamera ozelligi yakinda eklenecek')}
            disabled={isLoading}
            title="Kamera"
          >
            <Camera className="w-4 h-4" />
          </Button>
          
          <Button
            data-testid="mic-btn"
            size="icon"
            variant={isRecording ? 'destructive' : 'outline'}
            onClick={isRecording ? stopRecording : startRecording}
            disabled={isLoading}
            className={isRecording ? 'animate-pulse' : ''}
            title="Sesli mesaj"
          >
            {isRecording ? <MicOff className="w-4 h-4" /> : <Mic className="w-4 h-4" />}
          </Button>
          
          <Input
            data-testid="chat-input"
            type="text"
            placeholder={selectedFile ? "Aciklama ekleyin (opsiyonel)..." : "Mesajinizi yazin..."}
            value={inputText}
            onChange={(e) => setInputText(e.target.value)}
            onKeyPress={(e) => {
              if (e.key === 'Enter' && !isRecording) {
                if (selectedFile) {
                  const msg = `Fatura yuklendi: ${selectedFile.name}${inputText ? '. ' + inputText : ''}`;
                  sendMessage(msg);
                  setSelectedFile(null);
                  setInputText('');
                } else if (inputText.trim()) {
                  sendMessage(inputText);
                }
              }
            }}
            disabled={isLoading || isRecording}
            className="flex-1"
          />
          
          <Button
            data-testid="send-btn"
            onClick={() => {
              if (selectedFile) {
                const msg = `Fatura yuklendi: ${selectedFile.name}${inputText ? '. ' + inputText : ''}`;
                sendMessage(msg);
                setSelectedFile(null);
                setInputText('');
              } else if (inputText.trim()) {
                sendMessage(inputText);
              }
            }}
            disabled={isLoading || (!inputText.trim() && !selectedFile) || isRecording}
            className="bg-indigo-600 hover:bg-indigo-700"
            size="icon"
          >
            <Send className="w-4 h-4" />
          </Button>
        </div>
        
        <p className="text-xs text-slate-400 mt-2 text-center">
          {selectedFile ? 'Aciklama yazin ve Enter\'a basin veya Gonder\'e tiklayin' : 'Fatura yukleyin veya mesaj yazin'}
        </p>
      </div>
    </div>
  );
};

export default ChatBot;
