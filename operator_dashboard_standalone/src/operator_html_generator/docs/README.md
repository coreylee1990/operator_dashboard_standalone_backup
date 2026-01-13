# Operator HTML Generator Documentation

This folder contains comprehensive documentation for the Operator HTML Generator system, based on real-world troubleshooting and development experience.

## Documentation Files

### 📊 [ANALYTICS_DATA_GUIDE.md](./ANALYTICS_DATA_GUIDE.md)
**Complete system architecture and troubleshooting guide**
- Data flow pipeline documentation
- Data structure reference with examples
- Common issues and solutions
- Debugging strategies and best practices
- Performance considerations and future enhancements

### 🔧 [DISTRIBUTION_CHARTS_TROUBLESHOOTING.md](./DISTRIBUTION_CHARTS_TROUBLESHOOTING.md)
**Specific troubleshooting guide for the "No Duration Data" issue**
- Detailed root cause analysis
- Step-by-step solution implementation
- Verification and prevention strategies
- Common variations and debugging workflow

## Quick Reference

### Most Common Issues

1. **Distribution Charts Show "No Data"**
   - **Cause**: Missing `first_appeared` field calculation
   - **Solution**: Pass `operator_history` to analytics data preparation
   - **File**: `data_preparers/analytics_data.py`

2. **Date Format Inconsistencies**
   - **Cause**: Multiple date formats in source data
   - **Solution**: Multi-format date parsing
   - **Prevention**: Standardize date formats at data source

3. **Missing Field Dependencies**
   - **Cause**: Assumptions about data structure
   - **Solution**: Use `.get()` with defaults and implement fallbacks
   - **Prevention**: Data validation at pipeline stages

### Key Files to Know

- `data_preparers/analytics_data.py` - Core analytics data processing
- `html_generator.py` - Main orchestration and data flow
- `static/js/analytics-dashboard.js` - Frontend chart rendering
- `templates/components/Sheets/analytics_dashboard.html` - Analytics UI template

### Debugging Workflow

1. Check browser console for error messages
2. Verify HTML file timestamp for recent updates
3. Add temporary debug logging to track data flow
4. Test with smaller data subset to isolate issues
5. Validate data structure at each pipeline stage

## Contributing to Documentation

When encountering new issues or implementing solutions:

1. **Document the problem** - Include symptoms, root cause, and impact
2. **Detail the solution** - Provide code examples and implementation steps
3. **Add prevention strategies** - Help avoid similar issues in the future
4. **Update this README** - Keep the quick reference current

## Getting Help

For issues not covered in these guides:
1. Check console logs for specific error messages
2. Add debug logging to isolate the problem area
3. Verify data structure integrity at each processing stage
4. Test with a small subset of data to isolate issues

---

*This documentation is maintained based on real troubleshooting experience and should be updated as new issues and solutions are discovered.* 