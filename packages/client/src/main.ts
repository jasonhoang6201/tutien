import Phaser from 'phaser';
import { loadSettings } from './config';
import { LocalSession, RemoteSession, type Session } from './net/session';
import { GameScene } from './scenes/GameScene';

// ?room=ten-phong → chơi online qua Durable Object; không có → chơi offline (World chạy trong trình duyệt).
const params = new URLSearchParams(location.search);
const room = params.get('room');
const name = params.get('name') || 'Người chơi';
const champ = params.get('champ') || 'tieu-viem';
const session: Session = room ? new RemoteSession(room, name, champ) : new LocalSession(name, champ);
const settings = loadSettings();

const start = () => {
  const game = new Phaser.Game({
    type: Phaser.WEBGL,
    parent: 'game',
    backgroundColor: '#0b1210',
    scale: { mode: Phaser.Scale.RESIZE, width: window.innerWidth, height: window.innerHeight },
    render: { antialias: true, roundPixels: true, maxLights: 32 },
    scene: [],
  });
  game.scene.add('game', GameScene, true, { session, settings });
  // chỉ bản dev: để kiểm tra tự động từ console (gửi input, đo FPS)
  if (import.meta.env.DEV) (window as unknown as { __game: Phaser.Game }).__game = game;
};
// Chờ font tải xong để chữ trên canvas không dùng font dự phòng.
(document.fonts?.ready ?? Promise.resolve()).then(start);
