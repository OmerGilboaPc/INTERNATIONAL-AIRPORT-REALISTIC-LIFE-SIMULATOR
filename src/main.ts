import '@fontsource-variable/inter';
import './ui/style.css';
import { Game } from './game';
const g = new Game(); (window as any).game = g; g.start().catch(e => { console.error(e); (window as any).ready = 'failed'; const l = document.querySelector('#load .msg'); if (l) l.textContent = 'Could not start: ' + (e?.message || e); });
