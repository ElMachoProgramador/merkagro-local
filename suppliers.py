"""Supplier master data. Identity and accounting provenance are never rewritten."""
import json,re,secrets,unicodedata

FIELDS={'name':140,'document':50,'contact_name':160,'phone':60,'email':254,'address':400,'notes':2000}

def normalized(value):return ' '.join(unicodedata.normalize('NFKC',value).casefold().split())
def document_key(value):return re.sub(r'[\s.\-]','',unicodedata.normalize('NFKC',value)).casefold()
def migrate(c,stamp):
    columns={r['name'] for r in c.execute('PRAGMA table_info(suppliers)')}
    for name in FIELDS:
        if name not in columns:c.execute(f"ALTER TABLE suppliers ADD COLUMN {name} TEXT NOT NULL DEFAULT ''")
    if 'version' not in columns:c.execute('ALTER TABLE suppliers ADD COLUMN version INTEGER NOT NULL DEFAULT 1')
    if not c.execute("SELECT 1 FROM meta WHERE key='suppliers_master_v1'").fetchone():
        c.execute("INSERT INTO meta VALUES('suppliers_master_v1',?)",(stamp,))

def save(c,p,stamp):
    if set(p)-set(FIELDS)-{'id','version'}:raise ValueError('Campo no permitido en los datos del proveedor.')
    before=None
    if 'id' in p:
        if type(p['id']) is not int or p['id']<=0:raise ValueError('Proveedor no válido.')
        row=c.execute('SELECT * FROM suppliers WHERE id=?',(p['id'],)).fetchone()
        if not row:raise ValueError('Proveedor no encontrado.')
        before=dict(row)
        if type(p.get('version')) is not int or p['version']!=before['version']:raise ValueError('Este proveedor cambió en otra ventana. Actualiza antes de volver a editarlo.')
    values={}
    for field,limit in FIELDS.items():
        value=p.get(field,before.get(field,'') if before else '')
        if not isinstance(value,str):raise ValueError('Los datos del proveedor deben ser texto.')
        value=value.strip()
        if field=='name':value=' '.join(value.split())
        if len(value)>limit or any(ord(ch)<32 and ch not in '\n\t' for ch in value):raise ValueError('Revisa el campo '+field+': texto demasiado largo o no permitido.')
        values[field]=value
    if not values['name']:raise ValueError('Ingresa el nombre o razón social del proveedor.')
    if values['email'] and not re.fullmatch(r'[^\s@<>]+@[^\s@<>]+\.[^\s@<>]+',values['email']):raise ValueError('Ingresa un correo válido o deja el campo vacío.')
    for row in c.execute('SELECT id,name,document FROM suppliers'):
        if before and row['id']==before['id']:continue
        changed_name=not before or normalized(before['name'])!=normalized(values['name'])
        if changed_name and normalized(row['name'])==normalized(values['name']):raise ValueError('Ya existe un proveedor con ese nombre.')
        if values['document'] and document_key(values['document'])==document_key(row['document']):raise ValueError('Ya existe un proveedor con ese NIT o documento.')
    if before:
        c.execute('UPDATE suppliers SET '+','.join(field+'=?' for field in FIELDS)+',version=version+1 WHERE id=?',tuple(values.values())+(before['id'],))
        sid=before['id'];action='editar proveedor'
    else:
        sid=c.execute("INSERT INTO suppliers(name,sheet,in_summary,original_balance,original_cell,document,contact_name,phone,email,address,notes) VALUES(?,?,1,0,'',?,?,?,?,?,?)",(values['name'],'Nuevo-'+secrets.token_hex(8),values['document'],values['contact_name'],values['phone'],values['email'],values['address'],values['notes'])).lastrowid
        action='nuevo proveedor'
    after=dict(c.execute('SELECT * FROM suppliers WHERE id=?',(sid,)).fetchone())
    c.execute('INSERT INTO audit(created,action,payload) VALUES(?,?,?)',(stamp,action,json.dumps({'before':before,'after':after},ensure_ascii=False)))
    return {'ok':True,'id':sid,'version':after['version']}
