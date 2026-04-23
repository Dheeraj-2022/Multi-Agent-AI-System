import { Link, useLocation } from 'react-router-dom';
import {
  MessageSquare,
  Activity,
  BookOpen,
  Settings,
  Bot,
  Sparkles,
} from 'lucide-react';
import clsx from 'clsx';
import HealthBadge from './HealthBadge';

const navItems = [
  { to: '/', icon: MessageSquare, label: 'Chat' },
];

export default function Sidebar() {
  const location = useLocation();

  return (
    <aside className="w-[68px] h-full flex flex-col items-center py-4 border-r border-[#1e1e2e] bg-[#08080d]">
      {/* Logo */}
      <div className="mb-8 flex flex-col items-center gap-1">
        <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-brand-500 to-purple-600 flex items-center justify-center shadow-lg shadow-brand-600/20">
          <Bot size={22} className="text-white" />
        </div>
        <Sparkles size={10} className="text-brand-400 opacity-60" />
      </div>

      {/* Navigation */}
      <nav className="flex-1 flex flex-col gap-1">
        {navItems.map(({ to, icon: Icon, label }) => {
          const isActive = location.pathname === to;
          return (
            <Link
              key={to}
              to={to}
              title={label}
              className={clsx(
                'w-10 h-10 flex items-center justify-center rounded-xl transition-all duration-200',
                isActive
                  ? 'bg-brand-600/20 text-brand-400 shadow-sm shadow-brand-600/10'
                  : 'text-gray-500 hover:text-gray-300 hover:bg-white/5',
              )}
            >
              <Icon size={20} />
            </Link>
          );
        })}
      </nav>

      {/* Health & Settings */}
      <div className="flex flex-col items-center gap-3 mt-auto">
        <HealthBadge />
      </div>
    </aside>
  );
}
