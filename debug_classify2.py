import importlib, sys
if 'src.classifier' in sys.modules:
    importlib.reload(sys.modules['src.classifier'])
from src.classifier import classify

result = classify("PCLNR2525M12", debug=True)
print('group = ' + repr(result.group))
print('confidence = ' + repr(result.confidence))
print('reason = ' + repr(result.reason))
print('category_target = ' + str(result.category_target))