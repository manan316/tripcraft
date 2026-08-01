import { render, screen } from '@testing-library/react';
import { describe, it, expect } from 'vitest';
import LoadingProgress from './LoadingProgress';

describe('LoadingProgress', () => {
  it('renders nothing when isLoading is false', () => {
    const { container } = render(<LoadingProgress isLoading={false} />);
    expect(container.firstChild).toBeNull();
  });

  it('renders the initial loading stage when isLoading is true', () => {
    render(<LoadingProgress isLoading={true} />);
    expect(screen.getByRole('status')).toBeInTheDocument();
    expect(screen.getByText(/Locating destination/i)).toBeInTheDocument();
  });
});
