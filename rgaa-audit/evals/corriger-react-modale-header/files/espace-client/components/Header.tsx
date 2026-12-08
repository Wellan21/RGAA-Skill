import Link from 'next/link';
import { useState } from 'react';
import styles from './Header.module.css';

export default function Header() {
  const [open, setOpen] = useState(false);

  return (
    <div className={styles.header}>
      <Link href="/">
        <img src="/logo-banque.png" className={styles.logo} />
      </Link>

      <div className={styles.burger} onClick={() => setOpen(!open)}>
        <span /><span /><span />
      </div>

      {open && (
        <ul className={styles.menu}>
          <li><Link href="/comptes">Mes comptes</Link></li>
          <li><Link href="/virements">Virements</Link></li>
          <li><Link href="/profil">Mon profil</Link></li>
        </ul>
      )}

      <form className={styles.search} role="search">
        <label for="q" className="sr-only">Rechercher</label>
        <input id="q" type="text" />
        <button type="submit">OK</button>
      </form>
    </div>
  );
}
