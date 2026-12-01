import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import EmptyState from '../components/ui/EmptyState';

describe('EmptyState', () => {
  it('renders title and description', () => {
    render(
      <EmptyState
        title="No data found"
        description="There is nothing to show here."
      />
    );
    expect(screen.getByText('No data found')).toBeInTheDocument();
    expect(screen.getByText('There is nothing to show here.')).toBeInTheDocument();
  });

  it('renders icon', () => {
    render(<EmptyState icon="📝" title="Empty" />);
    expect(screen.getByText('📝')).toBeInTheDocument();
  });

  it('renders action button', () => {
    render(
      <EmptyState
        title="No items"
        action={<button>Create Item</button>}
      />
    );
    expect(screen.getByText('Create Item')).toBeInTheDocument();
  });

  it('applies compact class when compact is true', () => {
    const { container } = render(
      <EmptyState title="Compact" compact />
    );
    expect(container.firstChild.className).toContain('py-8');
  });

  it('applies default padding when compact is false', () => {
    const { container } = render(
      <EmptyState title="Full" />
    );
    expect(container.firstChild.className).toContain('py-16');
  });
});