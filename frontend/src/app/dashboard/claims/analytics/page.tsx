'use client';

import { useState, useMemo, useCallback } from 'react';
import { useQuery } from '@tanstack/react-query';
import { AgGridReact } from 'ag-grid-react';
import { ColDef, GridReadyEvent, FilterChangedEvent } from 'ag-grid-community';
import 'ag-grid-community/styles/ag-grid.css';
import 'ag-grid-community/styles/ag-theme-alpine.css';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { claimsAPI } from '@/lib/api';
import { Download, Filter, RefreshCw } from 'lucide-react';

// Demo data
const demoClaimData = [
  { claim_id: 'CLM-2026-0001', patient: 'John Smith', payer: 'Aetna', cpt: '99213', icd10: 'J06.9', billed: 2500, status: 'denied', denial_code: 'N290', risk: 87, dos: '2026-04-15', provider: 'Dr. Adams', modifier: '25', pos: '11' },
  { claim_id: 'CLM-2026-0002', patient: 'Sarah Johnson', payer: 'UnitedHealth', cpt: '99214', icd10: 'M54.5', billed: 4200, status: 'submitted', denial_code: '', risk: 42, dos: '2026-04-18', provider: 'Dr. Baker', modifier: '', pos: '11' },
  { claim_id: 'CLM-2026-0003', patient: 'Michael Chen', payer: 'Cigna', cpt: '99215', icd10: 'E11.9', billed: 6800, status: 'paid', denial_code: '', risk: 12, dos: '2026-04-20', provider: 'Dr. Chen', modifier: '', pos: '22' },
  { claim_id: 'CLM-2026-0004', patient: 'Emily Davis', payer: 'BlueCross', cpt: '99203', icd10: 'I10', billed: 3100, status: 'denied', denial_code: 'MA04', risk: 92, dos: '2026-04-22', provider: 'Dr. Davis', modifier: '59', pos: '11' },
  { claim_id: 'CLM-2026-0005', patient: 'Robert Williams', payer: 'Humana', cpt: '99204', icd10: 'K21.0', billed: 5400, status: 'pending', denial_code: '', risk: 65, dos: '2026-04-25', provider: 'Dr. Evans', modifier: '', pos: '11' },
  { claim_id: 'CLM-2026-0006', patient: 'Lisa Brown', payer: 'Aetna', cpt: '99213', icd10: 'N39.0', billed: 1800, status: 'paid', denial_code: '', risk: 8, dos: '2026-04-28', provider: 'Dr. Foster', modifier: '', pos: '11' },
  { claim_id: 'CLM-2026-0007', patient: 'David Wilson', payer: 'Medicare', cpt: '99205', icd10: 'G43.909', billed: 7200, status: 'denied', denial_code: 'M76', risk: 95, dos: '2026-05-01', provider: 'Dr. Garcia', modifier: '26', pos: '22' },
  { claim_id: 'CLM-2026-0008', patient: 'Jennifer Martinez', payer: 'UnitedHealth', cpt: '99214', icd10: 'J45.20', billed: 3900, status: 'submitted', denial_code: '', risk: 55, dos: '2026-05-03', provider: 'Dr. Harris', modifier: '', pos: '11' },
  { claim_id: 'CLM-2026-0009', patient: 'Thomas Garcia', payer: 'BlueCross', cpt: '99213', icd10: 'M79.3', billed: 2100, status: 'paid', denial_code: '', risk: 15, dos: '2026-05-05', provider: 'Dr. Adams', modifier: '', pos: '11' },
  { claim_id: 'CLM-2026-0010', patient: 'Nancy Lee', payer: 'Medicare', cpt: '99215', icd10: 'C50.911', billed: 8500, status: 'pending', denial_code: '', risk: 78, dos: '2026-05-07', provider: 'Dr. Baker', modifier: '25', pos: '22' },
  { claim_id: 'CLM-2026-0011', patient: 'Chris Taylor', payer: 'Cigna', cpt: '99204', icd10: 'F32.1', billed: 4600, status: 'denied', denial_code: 'CO16', risk: 88, dos: '2026-05-08', provider: 'Dr. Chen', modifier: '', pos: '11' },
  { claim_id: 'CLM-2026-0012', patient: 'Amanda White', payer: 'Humana', cpt: '99213', icd10: 'R10.9', billed: 2300, status: 'paid', denial_code: '', risk: 22, dos: '2026-05-10', provider: 'Dr. Davis', modifier: '', pos: '11' },
];

export default function ClaimAnalyticsPage() {
  const [filteredCount, setFilteredCount] = useState(demoClaimData.length);

  const { data: apiClaims } = useQuery({
    queryKey: ['claims-list'],
    queryFn: () => claimsAPI.list({ page: 1, size: 100 }).then(r => r.data?.items || []),
  });

  const rowData = apiClaims?.length ? apiClaims : demoClaimData;

  const columnDefs: ColDef[] = useMemo(() => [
    { field: 'claim_id', headerName: 'Claim ID', width: 160, pinned: 'left', filter: 'agTextColumnFilter' },
    { field: 'patient', headerName: 'Patient', width: 150, filter: 'agTextColumnFilter' },
    { field: 'payer', headerName: 'Payer', width: 130, filter: 'agSetColumnFilter' },
    { field: 'cpt', headerName: 'CPT', width: 90, filter: 'agTextColumnFilter' },
    { field: 'icd10', headerName: 'ICD-10', width: 110, filter: 'agTextColumnFilter' },
    { field: 'modifier', headerName: 'Mod', width: 70 },
    { field: 'pos', headerName: 'POS', width: 70 },
    {
      field: 'billed', headerName: 'Billed', width: 120,
      valueFormatter: (params) => `$${params.value?.toLocaleString() || 0}`,
      filter: 'agNumberColumnFilter',
    },
    {
      field: 'status', headerName: 'Status', width: 120,
      filter: 'agSetColumnFilter',
      cellRenderer: (params: any) => {
        const colors: Record<string, string> = {
          denied: 'bg-red-900/50 text-red-300 border-red-700',
          paid: 'bg-emerald-900/50 text-emerald-300 border-emerald-700',
          submitted: 'bg-blue-900/50 text-blue-300 border-blue-700',
          pending: 'bg-amber-900/50 text-amber-300 border-amber-700',
        };
        const cls = colors[params.value] || 'bg-gray-700 text-gray-300';
        return `<span class="px-2 py-0.5 rounded-full text-xs border ${cls}">${params.value}</span>`;
      },
    },
    { field: 'denial_code', headerName: 'Denial Code', width: 120, filter: 'agTextColumnFilter' },
    {
      field: 'risk', headerName: 'Risk Score', width: 120,
      filter: 'agNumberColumnFilter',
      cellRenderer: (params: any) => {
        const v = params.value;
        const color = v >= 80 ? 'text-red-400' : v >= 50 ? 'text-amber-400' : 'text-emerald-400';
        return `<span class="font-semibold ${color}">${v}%</span>`;
      },
    },
    { field: 'dos', headerName: 'Service Date', width: 130, filter: 'agDateColumnFilter' },
    { field: 'provider', headerName: 'Provider', width: 130, filter: 'agTextColumnFilter' },
  ], []);

  const defaultColDef = useMemo(() => ({
    sortable: true,
    resizable: true,
    filter: true,
  }), []);

  const onFilterChanged = useCallback((event: FilterChangedEvent) => {
    setFilteredCount(event.api.getDisplayedRowCount());
  }, []);

  const onGridReady = useCallback((event: GridReadyEvent) => {
    event.api.sizeColumnsToFit();
  }, []);

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold bg-gradient-to-r from-blue-400 to-cyan-400 bg-clip-text text-transparent">
            Claim Analytics
          </h1>
          <p className="text-gray-400 mt-1">Enterprise claim grid with advanced filtering and analytics</p>
        </div>
        <div className="flex gap-2">
          <Button variant="outline" size="sm">
            <Filter className="h-4 w-4 mr-2" />
            Filters
          </Button>
          <Button variant="outline" size="sm">
            <Download className="h-4 w-4 mr-2" />
            Export CSV
          </Button>
          <Button size="sm">
            <RefreshCw className="h-4 w-4 mr-2" />
            Refresh
          </Button>
        </div>
      </div>

      {/* Summary Cards */}
      <div className="grid grid-cols-1 md:grid-cols-5 gap-3">
        <Card>
          <CardContent className="p-4 text-center">
            <p className="text-xs text-gray-400">Total Claims</p>
            <p className="text-xl font-bold text-white">{rowData.length}</p>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="p-4 text-center">
            <p className="text-xs text-gray-400">Denied</p>
            <p className="text-xl font-bold text-red-400">
              {rowData.filter((r: any) => r.status === 'denied').length}
            </p>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="p-4 text-center">
            <p className="text-xs text-gray-400">High Risk</p>
            <p className="text-xl font-bold text-amber-400">
              {rowData.filter((r: any) => r.risk >= 70).length}
            </p>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="p-4 text-center">
            <p className="text-xs text-gray-400">Total Billed</p>
            <p className="text-xl font-bold text-emerald-400">
              ${rowData.reduce((s: number, r: any) => s + (r.billed || 0), 0).toLocaleString()}
            </p>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="p-4 text-center">
            <p className="text-xs text-gray-400">Showing</p>
            <p className="text-xl font-bold text-blue-400">{filteredCount}</p>
          </CardContent>
        </Card>
      </div>

      {/* AG Grid */}
      <Card>
        <CardContent className="p-0">
          <div className="ag-theme-alpine-dark" style={{ height: 520, width: '100%' }}>
            <AgGridReact
              rowData={rowData}
              columnDefs={columnDefs}
              defaultColDef={defaultColDef}
              animateRows={true}
              pagination={true}
              paginationPageSize={20}
              rowSelection="multiple"
              suppressRowClickSelection={true}
              onFilterChanged={onFilterChanged}
              onGridReady={onGridReady}
              enableCellTextSelection={true}
            />
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
