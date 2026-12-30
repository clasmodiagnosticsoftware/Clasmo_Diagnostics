const RESULT_FIELD_SELECTOR = [
  'input.tre-value-input',
  'select.tre-value-select',
  'input.clasmo-report-result-input',
  'select.clasmo-report-result-select',
  '.manual-entry-result input',
].join(', ');

function isEditableResultField(element) {
  if (!element || element.disabled || element.readOnly) return false;
  if (element.closest('.print-only')) return false;
  const style = window.getComputedStyle(element);
  return style.display !== 'none' && style.visibility !== 'hidden';
}

export function focusNextResultField(current) {
  const fields = [...document.querySelectorAll(RESULT_FIELD_SELECTOR)].filter(isEditableResultField);
  const index = fields.indexOf(current);
  if (index < 0) return;
  const next = fields[index + 1];
  if (!next) return;
  next.focus();
  if (next.tagName === 'INPUT' && typeof next.select === 'function') {
    next.select();
  }
}

export function handleResultFieldEnter(event) {
  if (event.key !== 'Enter') return;
  if (event.shiftKey || event.altKey || event.ctrlKey || event.metaKey) return;
  if (event.nativeEvent?.isComposing) return;
  event.preventDefault();
  event.stopPropagation();
  focusNextResultField(event.currentTarget);
}
