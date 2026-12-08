import styles from './ConfirmModal.module.css';

type Props = {
  open: boolean;
  amount: number;
  onConfirm: () => void;
  onClose: () => void;
};

export default function ConfirmModal({ open, amount, onConfirm, onClose }: Props) {
  if (!open) return null;

  return (
    <div className={styles.overlay}>
      <div className={styles.modal}>
        <span className={styles.close} onClick={onClose}>×</span>
        <div className={styles.title}>Confirmer le virement</div>
        <p>Vous allez effectuer un virement de {amount} €.</p>
        <div className={styles.actions}>
          <button onClick={onClose}>Annuler</button>
          <button onMouseDown={onConfirm} className={styles.primary}>Valider</button>
        </div>
      </div>
    </div>
  );
}
