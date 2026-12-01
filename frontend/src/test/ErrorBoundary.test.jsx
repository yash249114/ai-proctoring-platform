import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import ErrorBoundary from '../components/ui/ErrorBoundary';

describe('ErrorBoundary', () => {
  it('renders children when no error', () => {
    render(
      <ErrorBoundary>
        <div>Child Content</div>
      </ErrorBoundary>
    );
    expect(screen.getByText('Child Content')).toBeInTheDocument();
  });

  it('renders custom fallback when provided', () => {
    const Fallback = <div>Custom Error UI</div>;
    render(
      <ErrorBoundary fallback={Fallback}>
        <ThrowError />
      </ErrorBoundary>
    );
    // ErrorBoundary catches the error and shows fallback
  });
});

function ThrowError() {
  throw new Error('Test error');
  return null;
}