import io,json,os,sqlite3,tempfile,threading,unittest,urllib.request,urllib.error,uuid
from pathlib import Path
import app
import suppliers

class SupplierTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.root=Path(self.temp.name);app.DATA=self.root/'data';app.ASSETS=self.root/'assets';app.ASSETS.mkdir();app.CLOSING=False;app.UPDATES=None
        zero={str(d):0 for d in app.DENOMS};(app.ASSETS/'seed.json').write_text(json.dumps({'suppliers':[],'entries':[],'cash':[{'name':'Prueba','counts':zero}],'sources':[],'summary_balance':0}),encoding='utf-8');(app.ASSETS/'monthly_seed.json').write_text('[]')
        app.initialize();self.server=app.ThreadingHTTPServer(('127.0.0.1',0),app.Handler);self.thread=threading.Thread(target=self.server.serve_forever,daemon=True);self.thread.start();self.base=f'http://127.0.0.1:{self.server.server_port}'
    def tearDown(self):
        self.server.shutdown();self.server.server_close();self.thread.join();self.temp.cleanup()
    def post(self,p,token=True):
        req=urllib.request.Request(self.base+'/api/supplier',json.dumps(p).encode(),headers={'Content-Type':'application/json','X-Merkagro-Token':app.TOKEN if token else 'invalid'})
        try:
            with urllib.request.urlopen(req,timeout=5) as r:return r.status,json.load(r)
        except urllib.error.HTTPError as e:
            with e:return e.code,json.load(e)
    def create(self,**kw):
        code,result=self.post({'name':'Proveedor sintético',**kw});self.assertEqual(code,200,result);return result
    def test_create_edit_preserves_invoices_and_payments(self):
        first=self.create(document='900.123.456-7',phone='3000000000',email='prueba@example.invalid');sid=first['id']
        with app.connect() as c:
            invoice=app.ledger.invoice(c,{'supplier_id':sid,'date':'2026-12-01','invoice':'TEST-001','amount':500000,'operation_key':uuid.uuid4().hex},'2026-12-13','stamp')['entry_id']
            app.ledger.pay(c,{'supplier_id':sid,'date':'2026-12-13','receipt':'TEST-REC','method':'EFECTIVO','allocations':[{'invoice_id':invoice,'amount':125000}],'operation_key':uuid.uuid4().hex},'2026-12-13','stamp')
            previous=[tuple(row) for row in c.execute('SELECT * FROM entries')];allocation=[tuple(row) for row in c.execute('SELECT * FROM allocations')];origin=dict(c.execute('SELECT * FROM suppliers WHERE id=?',(sid,)).fetchone())
        code,result=self.post({'id':sid,'version':1,'name':'Proveedor actualizado','contact_name':'Persona sintética','address':'Dirección de prueba','notes':'Ficha actualizada'})
        self.assertEqual(code,200,result);self.assertEqual(result['id'],sid);self.assertEqual(result['version'],2)
        with app.connect() as c:
            self.assertEqual([tuple(row) for row in c.execute('SELECT * FROM entries')],previous);self.assertEqual([tuple(row) for row in c.execute('SELECT * FROM allocations')],allocation)
            view=app.ledger.view(c,sid,'2026-12-13');self.assertEqual(view['balance'],375000);self.assertEqual(view['supplier']['name'],'Proveedor actualizado')
            for field in ['sheet','in_summary','original_balance','original_cell']:self.assertEqual(view['supplier'][field],origin[field])
            audit=json.loads(c.execute("SELECT payload FROM audit WHERE action='editar proveedor'").fetchone()[0]);self.assertEqual(audit['before']['name'],'Proveedor sintético');self.assertEqual(audit['after']['name'],'Proveedor actualizado')
        app.initialize();self.assertEqual(app.state()['suppliers'][0]['phone'],'3000000000')
    def test_duplicates_validation_and_concurrency(self):
        first=self.create(document='900.123.456-7');sid=first['id']
        for p in [{'name':'  PROVEEDOR   SINTÉTICO  '},{'name':'Otra empresa','document':'9001234567'},{'name':''},{'name':'x'*141},{'name':'Nuevo','email':'mal-correo'},{'name':'Nuevo','original_balance':1},{'id':True,'version':1,'name':'Nuevo'}]:
            code,result=self.post(p);self.assertEqual(code,400,(p,result))
        self.assertEqual(self.post({'name':'No autorizado'},token=False)[0],403)
        self.assertEqual(self.post({'id':sid,'version':1,'name':'Corregido'})[0],200)
        self.assertEqual(self.post({'id':sid,'version':1,'name':'Cambio obsoleto'})[0],400)
        self.assertEqual(app.state()['suppliers'][0]['name'],'Corregido')
        self.assertEqual(self.post({'id':999,'version':1,'name':'No existe'})[0],400)
    def test_migration_keeps_legacy_accounts_and_creates_backup(self):
        first=self.create();sid=first['id']
        with app.connect() as c:
            for name in ['document','contact_name','phone','email','address','notes','version']:c.execute('ALTER TABLE suppliers DROP COLUMN '+name)
            c.execute("DELETE FROM meta WHERE key='suppliers_master_v1'")
            before=tuple(c.execute('SELECT * FROM suppliers WHERE id=?',(sid,)).fetchone())
        app.initialize();app.initialize()
        with app.connect() as c:
            row=c.execute('SELECT * FROM suppliers WHERE id=?',(sid,)).fetchone();self.assertEqual(tuple(row)[:len(before)],before);self.assertEqual(row['version'],1);self.assertEqual(row['email'],'');self.assertEqual(c.execute('SELECT count(*) FROM suppliers').fetchone()[0],1)
        self.assertTrue((app.DATA/'copias/Antes-de-modulo-proveedores.sqlite3').exists())
        backup=app.backup()
        with sqlite3.connect(backup,factory=app.ClosedConnection) as c:self.assertEqual(c.execute('PRAGMA integrity_check').fetchone()[0],'ok')

if __name__=='__main__':unittest.main(verbosity=2)
