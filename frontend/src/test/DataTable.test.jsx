import { describe, it, expect } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import DataTable from '../components/ui/DataTable';

const columns = [
  { header: 'Name', accessor: 'name', bold: true },
  { header: 'Email', accessor: 'email' },
  { header: 'Role', accessor: 'role' },
];

const data = [
  { id: 1, name: 'Alice', email: 'alice@test.com', role: 'Admin' },
  { id: 2, name: 'Bob', email: 'bob@test.com', role: 'User' },
  { id: 3, name: 'Charlie', email: 'charlie@test.com', role: 'User' },
];

describe('DataTable', () => {
  it('renders column headers', () => {
    render(<DataTable columns={columns} data={data} />);
    expect(screen.getByText('Name')).toBeInTheDocument();
    expect(screen.getByText('Email')).toBeInTheDocument();
    expect(screen.getByText('Role')).toBeInTheDocument();
  });

  it('renders data rows', () => {
    render(<DataTable columns={columns} data={data} />);
    expect(screen.getByText('Alice')).toBeInTheDocument();
    expect(screen.getByText('Bob')).toBeInTheDocument();
    expect(screen.getByText('Charlie')).toBeInTheDocument();
  });

  it('renders empty state when no data', () => {
    render(<DataTable columns={columns} data={[]} emptyTitle="No users" />);
    expect(screen.getByText('No users')).toBeInTheDocument();
  });

  it('shows loading state', () => {
    const { container } = render(
      <DataTable columns={columns} data={[]} loading />
    );
    expect(container.querySelector('.animate-pulse')).toBeInTheDocument();
  });

  it('calls onRowClick when a row is clicked', () => {
    let clicked = null;
    render(
      <DataTable
        columns={columns}
        data={data}
        onRowClick={(row) => { clicked = row; }}
      />
    );
    fireEvent.click(screen.getByText('Alice'));
    expect(clicked).toEqual(data[0]);
  });

  it('searches data when searchable is true', () => {
    render(<DataTable columns={columns} data={data} searchable />);
    const searchInput = screen.getByPlaceholderText('Search...');
    fireEvent.change(searchInput, { target: { value: 'Alice' } });
    expect(screen.getByText('Alice')).toBeInTheDocument();
    expect(screen.queryByText('Bob')).not.toBeInTheDocument();
  });

  it('renders custom cell render functions', () => {
    const cols = [
      { header: 'Name', render: (row) => <strong>{row.name}</strong> },
    ];
    render(<DataTable columns={cols} data={data} />);
    expect(screen.getByText('Alice').tagName).toBe('STRONG');
  });
});