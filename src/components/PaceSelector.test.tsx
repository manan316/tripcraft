import { render, screen, fireEvent } from '@testing-library/react';
import { describe, it, expect, vi } from 'vitest';
import PaceSelector from './PaceSelector';

describe('PaceSelector', () => {
  it('renders all pace options', () => {
    render(<PaceSelector value="balanced" onChange={() => {}} />);
    expect(screen.getByRole('radio', { name: /Relaxed/ })).toBeInTheDocument();
    expect(screen.getByRole('radio', { name: /Balanced/ })).toBeInTheDocument();
    expect(screen.getByRole('radio', { name: /Packed/ })).toBeInTheDocument();
  });

  it('marks the active pace with aria-checked="true"', () => {
    render(<PaceSelector value="packed" onChange={() => {}} />);
    expect(screen.getByRole('radio', { name: /Packed/ })).toHaveAttribute('aria-checked', 'true');
    expect(screen.getByRole('radio', { name: /Balanced/ })).toHaveAttribute('aria-checked', 'false');
  });

  it('calls onChange with the new pace when an option is clicked', () => {
    const handleChange = vi.fn();
    render(<PaceSelector value="balanced" onChange={handleChange} />);
    
    fireEvent.click(screen.getByRole('radio', { name: /Relaxed/ }));
    expect(handleChange).toHaveBeenCalledWith('relaxed');
  });
});
