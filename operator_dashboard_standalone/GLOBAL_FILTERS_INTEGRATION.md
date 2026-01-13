# Global Filters Integration

## Overview

The global filters in the KPI Summary Cards component are now fully integrated with all smart tables in the dashboard. When you apply filters in the global filter section, they will automatically affect all data tables throughout the application.

## How It Works

### 1. Global Filter Controls
Located in the KPI Summary Cards section at the top of the dashboard:

- **Division Filter**: Filter by specific geographic divisions
- **Provider Filter**: Filter by specific service providers  
- **Operator Type Filter**: Choose between "All Operators (Ever)" or "Current Operators Only"
- **Date Range**: Filter by date range (From/To dates)
- **Status Filters**: Interactive status cards to select/deselect specific statuses

### 2. Real-Time Filtering
- Filters are applied **automatically** when you change any filter value
- No need to click "Apply" button for most changes
- Status cards can be clicked to toggle individual statuses on/off

### 3. Smart Table Integration
- All smart tables (Operators, Status Analysis, etc.) automatically receive filter updates
- A filter indicator appears at the top of each affected table
- Shows which filters are currently applied
- Provides option to clear global filters for individual tables

## Supported Filters

### Division Filter
- Filters all tables by the selected division
- Maps to table columns: `Division`, `division`, `div`, `Div`, `DIVISION`

### Provider Filter  
- Filters all tables by the selected provider
- Maps to table columns: `Provider`, `provider`, `company`, `Company`, `PROVIDER`

### Status Filter
- Filters all tables by selected status(es)
- Maps to table columns: `Current Status`, `Status`, `status`, `STATUS`, `state`, `State`

### Operator Type Filter
- **All Operators (Ever)**: Shows all operators in the dataset
- **Current Operators Only**: Excludes terminated/removed operators
- Maps to table columns: `Removed`, `removed`, `REMOVED`, `terminated`, `Terminated`

### Date Range Filter
- Filters by date ranges using snapshot dates
- Maps to table columns: `Snapshot Date`, `snapshot_date`, `Date`, `date`, `Latest Date`, `latest_date`, `First Appeared`, `first_appeared`

## User Experience

### Visual Indicators
1. **KPI Cards**: Update in real-time to show filtered statistics
2. **Table Indicators**: Blue/green banners show when global filters are applied
3. **Status Cards**: Visual feedback when statuses are selected/deselected
4. **Loading States**: Brief loading indicators during filter application

### Filter Management
- **Clear Individual**: Each table can clear its global filters independently
- **Reset All**: Use the status dashboard "All/None" buttons to select/deselect all statuses
- **Persistent State**: Filter selections persist while navigating between tabs

## Technical Implementation

### Event System
- Uses `globalFiltersChanged` custom event for communication
- KPI Cards emit filter changes
- Smart Tables listen for and apply filter changes
- Prevents circular filter loops

### Data Filtering
- Client-side filtering using DataTables search extensions
- Flexible column name mapping for different data structures
- Handles both object and array data formats

### Performance
- Efficient filtering using DataTables built-in search functions
- Minimal DOM manipulation
- Debounced updates for smooth user experience

## Troubleshooting

### Common Issues

1. **Filters not working**:
   - Check browser console for JavaScript errors
   - Ensure DataTables are fully initialized before applying filters
   - Verify column names match expected patterns

2. **Status cards not updating**:
   - Check that operator data is loaded (window.operators_data)
   - Verify status field names in the data
   - Ensure proper event listener attachment

3. **Performance issues**:
   - Large datasets may cause brief delays during filtering
   - Consider pagination settings for very large tables
   - Monitor browser console for performance warnings

### Debug Information
- Global filter events are logged to browser console
- Filter application status is shown in console
- Data structure validation messages available in console

## Future Enhancements

### Planned Features
- Server-side filtering for very large datasets
- Advanced filter presets and saved searches
- Filter history and undo functionality
- Export filtered data capabilities
- Performance optimizations for real-time filtering

### Customization
- Filter logic can be extended in smart_table.html
- Column mapping can be customized per table
- Custom filter types can be added to the system
- Styling can be modified via CSS custom properties

## Usage Examples

### Basic Filtering
1. Select a division from the Division dropdown
2. All tables automatically update to show only operators from that division
3. KPI cards recalculate statistics based on filtered data

### Advanced Filtering
1. Select "Current Operators Only" from Operator Type
2. Choose specific statuses by clicking status cards
3. Set a date range for recent activity
4. All tables and analytics update simultaneously

### Clearing Filters
1. Click "Clear Global Filters" button on any table
2. Use "None" button in status dashboard to deselect all statuses
3. Reset dropdowns to "All" options to remove specific filters
