<script>
  import { onMount } from 'svelte';
  import { getStats, getCategorySummary, getTransactionMonths } from '../lib/api.js';
  import { formatCurrency, currentPage, filterCategory, filterSource } from '../lib/stores.js';
  import CategoryChart from './CategoryChart.svelte';

  const monthNames = [
    'January', 'February', 'March', 'April', 'May', 'June',
    'July', 'August', 'September', 'October', 'November', 'December',
  ];

  let months = $state([]);
  let selectedMonth = $state('');
  let stats = $state(null);
  let categorySummary = $state(null);
  let loading = $state(true);
  let error = $state(null);

  function formatMonth(month) {
    const [year, monthNumber] = month.split('-');
    return `${monthNames[parseInt(monthNumber, 10) - 1]} ${year}`;
  }

  function monthDateRange(month) {
    const [year, monthNumber] = month.split('-').map(Number);
    const lastDay = new Date(year, monthNumber, 0).getDate();
    return {
      start: `${month}-01`,
      end: `${month}-${lastDay.toString().padStart(2, '0')}`,
    };
  }

  async function loadData() {
    loading = true;
    error = null;
    try {
      if (selectedMonth) {
        const { start, end } = monthDateRange(selectedMonth);
        [stats, categorySummary] = await Promise.all([
          getStats(start, end),
          getCategorySummary(start, end),
        ]);
      } else {
        [stats, categorySummary] = await Promise.all([
          getStats(),
          getCategorySummary(),
        ]);
      }
    } catch (err) {
      error = err.message;
    } finally {
      loading = false;
    }
  }

  onMount(async () => {
    try {
      const result = await getTransactionMonths();
      months = result.months || [];
      if (months.length > 0) {
        selectedMonth = months[0];
      }
    } catch (err) {
      error = err.message;
      loading = false;
      return;
    }
    await loadData();
  });

  function handleCategorySelect(category) {
    filterCategory.set(category);
    filterSource.set('dashboard');
    currentPage.set('transactions');
  }
</script>

<div class="p-6 h-full overflow-y-auto">
  <div class="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3 mb-6">
    <h1 class="text-2xl font-bold text-gray-800 dark:text-gray-100">Dashboard</h1>

    {#if months.length > 0}
      <div class="flex items-center gap-2">
        <label for="dashboard-month" class="text-sm text-gray-500 dark:text-gray-400">Month</label>
        <select
          id="dashboard-month"
          bind:value={selectedMonth}
          onchange={loadData}
          disabled={loading}
          class="px-4 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-gray-100 focus:outline-none focus:ring-2 focus:ring-blue-500 disabled:opacity-50"
        >
          {#each months as month}
            <option value={month}>{formatMonth(month)}</option>
          {/each}
        </select>
      </div>
    {/if}
  </div>

  {#if loading}
    <div class="flex items-center justify-center h-64">
      <div class="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600"></div>
    </div>
  {:else if error}
    {#if error.includes('No bank statements imported')}
      <div class="flex flex-col items-center justify-center h-64 text-gray-500 dark:text-gray-400">
        <svg class="w-16 h-16 mb-4 opacity-50" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5" d="M19 11H5m14 0a2 2 0 012 2v6a2 2 0 01-2 2H5a2 2 0 01-2-2v-6a2 2 0 012-2m14 0V9a2 2 0 00-2-2M5 11V9a2 2 0 012-2m0 0V5a2 2 0 012-2h6a2 2 0 012 2v2M7 7h10" />
        </svg>
        <p class="text-lg font-medium">No bank statements imported</p>
        <div class="mt-3 text-sm text-left bg-gray-100 dark:bg-gray-800 rounded-lg p-4 max-w-md">
          <p class="mb-2">To get started:</p>
          <ol class="list-decimal list-inside space-y-1">
            <li>Place your bank statement PDFs in the <code class="bg-gray-200 dark:bg-gray-700 px-1 rounded">statements/</code> directory</li>
            <li>Run <code class="bg-gray-200 dark:bg-gray-700 px-1 rounded">bankbot import</code></li>
          </ol>
        </div>
      </div>
    {:else}
      <div class="bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800 rounded-lg p-4 text-red-700 dark:text-red-400">
        {error}
      </div>
    {/if}
  {:else}
    <!-- Stats Cards -->
    <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
      <div class="bg-white dark:bg-gray-800 rounded-lg shadow p-6">
        <div class="text-sm text-gray-500 dark:text-gray-400 mb-1">Total Transactions</div>
        <div class="text-2xl font-bold text-gray-900 dark:text-gray-100">
          {stats?.total_transactions?.toLocaleString() || 0}
        </div>
      </div>

      <div class="bg-white dark:bg-gray-800 rounded-lg shadow p-6">
        <div class="text-sm text-gray-500 dark:text-gray-400 mb-1">Statements Imported</div>
        <div class="text-2xl font-bold text-gray-900 dark:text-gray-100">
          {stats?.total_statements?.toLocaleString() || 0}
        </div>
      </div>

      <div class="bg-white dark:bg-gray-800 rounded-lg shadow p-6">
        <div class="text-sm text-gray-500 dark:text-gray-400 mb-1">Total Debits</div>
        <div class="text-2xl font-bold text-red-600 dark:text-red-400">
          {formatCurrency(stats?.total_debits || 0)}
        </div>
      </div>

      <div class="bg-white dark:bg-gray-800 rounded-lg shadow p-6">
        <div class="text-sm text-gray-500 dark:text-gray-400 mb-1">Total Credits</div>
        <div class="text-2xl font-bold text-green-600 dark:text-green-400">
          {formatCurrency(stats?.total_credits || 0)}
        </div>
      </div>
    </div>

    <!-- Category Chart -->
    {#if categorySummary?.categories?.length > 0}
      <div class="bg-white dark:bg-gray-800 rounded-lg shadow p-6">
        <h2 class="text-lg font-semibold mb-4 text-gray-800 dark:text-gray-100">Spending by Category</h2>
        <CategoryChart categories={categorySummary.categories} onselect={handleCategorySelect} />
      </div>
    {/if}
  {/if}
</div>
