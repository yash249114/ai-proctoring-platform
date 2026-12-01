import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import Badge, { StatusBadge } from '../components/ui/Badge';

describe('Badge', () => {
  it('renders with default variant', () => {
    render(<Badge>Test Badge</Badge>);
    const badge = screen.getByText('Test Badge');
    expect(badge).toBeInTheDocument();
    expect(badge.className).toContain('rounded-full');
  });

  it('renders with active variant', () => {
    render(<Badge variant="active">Active</Badge>);
    const badge = screen.getByText('Active');
    expect(badge.className).toContain('text-emerald-400');
  });

  it('renders with disqualified variant', () => {
    render(<Badge variant="disqualified">Disqualified</Badge>);
    const badge = screen.getByText('Disqualified');
    expect(badge.className).toContain('text-red-400');
  });

  it('applies custom className', () => {
    render(<Badge className="custom-class">Custom</Badge>);
    const badge = screen.getByText('Custom');
    expect(badge.className).toContain('custom-class');
  });
});

describe('StatusBadge', () => {
  it('renders "active" status', () => {
    render(<StatusBadge status="active" />);
    expect(screen.getByText('active')).toBeInTheDocument();
  });

  it('renders "disqualified" status', () => {
    render(<StatusBadge status="disqualified" />);
    expect(screen.getByText('disqualified')).toBeInTheDocument();
  });

  it('renders "passed" status', () => {
    render(<StatusBadge status="passed" />);
    expect(screen.getByText('passed')).toBeInTheDocument();
  });
});