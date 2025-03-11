with open('app.py', 'r') as f:
    lines = f.readlines()

# Fix line 500
if '))' in lines[499]:
    lines[499] = lines[499].replace('))]', ')]')

# Fix line 501
if '))' in lines[500]:
    lines[500] = lines[500].replace('))]', ')]')

with open('app.py', 'w') as f:
    f.writelines(lines)

print('Fixes applied') 