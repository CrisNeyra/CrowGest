import { useEffect, useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { Mail, MessageCircle, Download, X } from 'lucide-react';
import { toast } from 'sonner';
import { mailtoShareUrl, shareMessage, whatsappShareUrl } from '../../utils/shareLinks';

export default function ShareDocumentModal({
  isOpen,
  onClose,
  tipo,
  numero,
  partyName,
  total,
  defaultPhone = '',
  defaultEmail = '',
  onDownloadPdf,
}) {
  const [phone, setPhone] = useState(defaultPhone);
  const [email, setEmail] = useState(defaultEmail);

  useEffect(() => {
    if (isOpen) {
      setPhone(defaultPhone || '');
      setEmail(defaultEmail || '');
    }
  }, [isOpen, defaultPhone, defaultEmail]);

  if (!isOpen) return null;

  const text = shareMessage({ tipo, numero, partyName, total });
  const subject = `${tipo} ${numero} — Gest Crow`;

  const openWhatsApp = () => {
    const url = whatsappShareUrl(phone, text);
    if (!url) {
      toast.error('Ingresá un teléfono válido');
      return;
    }
    window.open(url, '_blank', 'noopener,noreferrer');
  };

  const openMail = () => {
    const body = `${text}\n\nDescargá el PDF desde el botón del sistema y adjuntarlo al correo (mailto no permite adjuntos).`;
    window.location.href = mailtoShareUrl({ to: email, subject, body });
  };

  return (
    <AnimatePresence>
      {isOpen && (
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          exit={{ opacity: 0 }}
          className="modal-overlay"
          onClick={onClose}
        >
          <motion.div
            initial={{ opacity: 0, scale: 0.95 }}
            animate={{ opacity: 1, scale: 1 }}
            exit={{ opacity: 0, scale: 0.95 }}
            className="modal-content max-w-md"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="mb-4 flex items-center justify-between">
              <h2 className="text-xl font-bold text-pastel-ink dark:text-slate-100">
                Compartir {numero}
              </h2>
              <button type="button" onClick={onClose} className="p-2 text-pastel-muted">
                <X size={20} />
              </button>
            </div>
            <p className="mb-4 text-sm text-pastel-muted">
              Se abre WhatsApp o el cliente de correo. El envío lo confirma el usuario. Descargá el
              PDF para adjuntarlo al mail.
            </p>
            <div className="space-y-3">
              <div>
                <label className="label">Teléfono (WhatsApp)</label>
                <input
                  value={phone}
                  onChange={(e) => setPhone(e.target.value)}
                  className="input-field"
                  placeholder="11 5555-1234"
                />
              </div>
              <div>
                <label className="label">Correo electrónico</label>
                <input
                  type="email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  className="input-field"
                  placeholder="contacto@empresa.com"
                />
              </div>
            </div>
            <div className="mt-5 grid grid-cols-1 gap-2">
              <button type="button" onClick={onDownloadPdf} className="btn-secondary w-full">
                <Download size={16} /> Descargar PDF
              </button>
              <button type="button" onClick={openWhatsApp} className="btn-primary w-full">
                <MessageCircle size={16} /> WhatsApp
              </button>
              <button type="button" onClick={openMail} className="btn-secondary w-full">
                <Mail size={16} /> Correo
              </button>
            </div>
          </motion.div>
        </motion.div>
      )}
    </AnimatePresence>
  );
}
