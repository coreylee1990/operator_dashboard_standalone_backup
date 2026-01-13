# Analytics Data System Guide

## Overview

This guide documents the analytics data system architecture, common issues, and troubleshooting approaches based on real-world problem-solving experience. It serves as a reference for future development and debugging.

## System Architecture

### Data Flow Pipeline

```
Raw Data (JSON) → Excel Generator → HTML Generator → Analytics Dashboard
     ↓                    ↓              ↓                    ↓
Detailed Records → Operator History → Template Data → D3.js Charts
```

### Key Components

1. **Data Loader** (`operator_excel_generator/data_loader.py`)
   - Loads raw JSON data with multiple encoding fallbacks
   - Handles UTF-16-LE and UTF-8-SIG encodings

2. **Data Processor** (`operator_excel_generator/data_processor.py`)
   - Extracts operator history and current info
   - Calculates status durations and transitions

3. **Analytics Data Preparer** (`src/operator_html_generator/data_preparers/analytics_data.py`)
   - Transforms processed data for D3.js visualizations
   - Calculates duration metrics for distribution charts

4. **HTML Generator** (`src/operator_html_generator/html_generator.py`)
   - Orchestrates data preparation and template rendering
   - Passes data between components

## Data Structure Reference

### Operator History Format
```python
operator_history = {
    "operator_name": {
        "2025-02-19": {
            "status": "REGISTRATION",
            "division": "Division A",
            "provider": "Provider X"
        },
        "2025-03-15": {
            "status": "APPROVED FOR LEASING",
            "division": "Division A", 
            "provider": "Provider X"
        }
        # ... more dates
    }
}
```

### Operator Info Format
```python
operator_info = {
    "operator_name": {
        "current_status": "IN-SERVICE",
        "latest_status": "IN-SERVICE",
        "division": "Division A",
        "provider": "Provider X",
        "latest_date": "2025-06-13",
        "first_appeared": "",  # Often empty - needs calculation
        "days_in_current_status": 0  # Often missing - needs calculation
    }
}
```

### Analytics Data Structure
```python
analytics_data = {
    "operators_data": [
        {
            "name": "operator_name",
            "status": "IN-SERVICE",
            "division": "Division A",
            "provider": "Provider X",
            "days_in_status": 45,  # Critical for distribution charts
            "first_appeared": "2025-02-19",
            "latest_date": "2025-06-13",
            "efficiency_score": 85.5,
            "risk_level": "LOW"
        }
    ],
    "time_series_data": {...},
    "status_distributions": {...},
    # ... other analytics sections
}
```

## Common Issues and Solutions

### Issue 1: Distribution Charts Show "No Duration Data"

**Symptoms:**
- Console shows "Extracted 0 valid durations from X operators"
- Distribution tab charts display "No data available"
- Histogram, box plot, and violin plot are empty

**Root Cause:**
- `first_appeared` field is empty in operator_info
- `days_in_current_status` field is missing
- Duration calculation fails without valid date ranges

**Solution:**
```python
# In prepare_operators_for_analytics()
if not first_appeared and operator_history and operator_name in operator_history:
    try:
        import pandas as pd
        operator_dates = list(operator_history[operator_name].keys())
        if operator_dates:
            date_objects = [pd.to_datetime(date) for date in operator_dates]
            first_date = min(date_objects)
            first_appeared = first_date.strftime('%Y-%m-%d')
    except Exception as e:
        first_appeared = ''

# Then calculate duration
if not days_in_status and first_appeared and latest_date:
    # Calculate days between first_appeared and latest_date
```

**Prevention:**
- Always pass `operator_history` to analytics data preparation
- Validate that duration fields are populated before chart rendering
- Add debug logging during development to track data flow

### Issue 2: Date Format Inconsistencies

**Symptoms:**
- Date parsing errors in console
- Inconsistent date calculations
- Some operators missing duration data

**Solution:**
```python
# Support multiple date formats
date_formats = ['%Y-%m-%d', '%m/%d/%Y', '%Y-%m-%d %H:%M:%S', '%m/%d/%Y %H:%M:%S']

for fmt in date_formats:
    try:
        parsed_date = datetime.strptime(date_string, fmt)
        break
    except ValueError:
        continue
```

### Issue 3: Missing Field Dependencies

**Symptoms:**
- KeyError exceptions for expected fields
- Incomplete analytics data
- Charts not rendering

**Solution:**
- Use `.get()` with defaults: `info.get('field_name', default_value)`
- Validate data structure before processing
- Implement fallback calculations for missing fields

## Debugging Strategies

### 1. Console Log Analysis
Look for these patterns in browser console:
```javascript
// Good signs
"Extracted 2776 valid durations from 2776 operators"
"Duration range: 1-180 days"

// Warning signs  
"Extracted 0 valid durations from 2776 operators"
"Duration range: No data"
```

### 2. Data Structure Inspection
Add temporary debug logging:
```python
print(f"DEBUG: Operator {name} - first_appeared: '{first_appeared}', latest_date: '{latest_date}', days: {days_in_status}")
```

### 3. HTML Generation Timestamps
Check file modification times to confirm updates:
```bash
Get-ChildItem reports/html_reports/operator_dashboard.html
```

### 4. Data Flow Validation
Verify data at each stage:
1. Raw data loading (encoding issues)
2. Operator history extraction (missing operators)
3. Analytics data preparation (field calculations)
4. Template rendering (data serialization)

## Best Practices

### 1. Data Validation
```python
def validate_operator_data(operator_info, operator_history):
    """Validate data integrity before processing"""
    issues = []
    
    for name, info in operator_info.items():
        if not info.get('latest_date'):
            issues.append(f"Missing latest_date for {name}")
        
        if name not in operator_history:
            issues.append(f"No history found for {name}")
    
    return issues
```

### 2. Graceful Error Handling
```python
try:
    # Data processing logic
    result = process_data(data)
except Exception as e:
    # Log error and provide fallback
    print(f"Error processing data: {e}")
    result = get_default_result()
```

### 3. Modular Data Preparation
- Keep data preparation functions focused on single responsibilities
- Pass all required dependencies explicitly
- Return consistent data structures

### 4. Testing Data Transformations
```python
def test_duration_calculation():
    """Test duration calculation with known data"""
    test_data = {
        'first_appeared': '2025-01-01',
        'latest_date': '2025-01-31'
    }
    expected_days = 30
    actual_days = calculate_duration(test_data)
    assert actual_days == expected_days
```

## Performance Considerations

### 1. Large Dataset Handling
- Process data in chunks for very large operator counts
- Use pandas for efficient date operations
- Cache calculated values when possible

### 2. Chart Rendering Optimization
- Limit histogram bins for large datasets
- Implement data sampling for visualization
- Use efficient D3.js update patterns

## Future Enhancements

### 1. Data Quality Monitoring
- Implement automated data validation checks
- Add alerts for missing critical fields
- Create data quality dashboards

### 2. Enhanced Analytics
- Add more statistical measures (confidence intervals, outlier detection)
- Implement predictive analytics for operator progression
- Create comparative analysis across time periods

### 3. Error Recovery
- Implement automatic data repair for common issues
- Add user-friendly error messages
- Create data export/import utilities for troubleshooting

## Troubleshooting Checklist

When analytics charts aren't working:

1. **Check Console Logs**
   - [ ] Look for "Extracted X valid durations" messages
   - [ ] Check for JavaScript errors
   - [ ] Verify data loading success messages

2. **Validate Data Structure**
   - [ ] Confirm `first_appeared` fields are populated
   - [ ] Check `latest_date` fields exist
   - [ ] Verify `days_in_status` calculations

3. **Verify Data Flow**
   - [ ] Confirm HTML file timestamp is recent
   - [ ] Check that analytics data preparation receives all parameters
   - [ ] Validate template data includes analytics_data

4. **Test Data Processing**
   - [ ] Add debug logging to track data transformations
   - [ ] Verify operator_history is passed to analytics functions
   - [ ] Check date parsing and calculation logic

## Contact and Support

For issues not covered in this guide:
1. Check console logs for specific error messages
2. Add debug logging to isolate the problem area
3. Verify data structure integrity at each processing stage
4. Test with a small subset of data to isolate issues

---

*This guide is based on real troubleshooting experience and should be updated as new issues and solutions are discovered.* 