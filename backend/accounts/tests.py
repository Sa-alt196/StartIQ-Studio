import json
from django.contrib.auth import get_user_model
from django.test import Client, TestCase
from django.core.management import call_command
from startups.models import Startup
from .views import COOKIE

class AuthenticationTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command('seed_demo')
        get_user_model().objects.create_superuser(username='reviewer',email='reviewer@example.com',password='Admin-Pass-482!')
    def post(self,client,path,data):
        token=client.get('/api/auth/csrf/').json()['csrfToken']
        return client.post(path,json.dumps(data),content_type='application/json',HTTP_X_CSRFTOKEN=token)
    def register(self,client,name,role='user'):
        return self.post(client,'/api/auth/register/',{'username':name,'email':name+'@example.com','password':'Strong-Example-482!','role':role})
    def login(self,client,name,password='Strong-Example-482!'):
        return self.post(client,'/api/auth/login/',{'username':name,'password':password})
    def test_registration_login_logout_and_revocation(self):
        c=Client(enforce_csrf_checks=True)
        self.assertEqual(self.register(c,'viewer').status_code,201)
        user=get_user_model().objects.get(username='viewer')
        self.assertNotEqual(user.password,'Strong-Example-482!')
        self.assertEqual(self.login(c,'viewer','wrong').status_code,401)
        r=self.login(c,'viewer');self.assertEqual(r.status_code,200);self.assertTrue(r.cookies[COOKIE]['httponly'])
        self.assertEqual(c.get('/api/auth/me/').json()['user']['role'],'user')
        self.assertEqual(c.get('/api/owner/startups/').status_code,403)
        self.assertEqual(c.get('/api/admin/pending/').status_code,403)
        token=c.cookies[COOKIE].value
        self.assertEqual(self.post(c,'/api/auth/logout/',{}).status_code,200)
        c.cookies[COOKIE]=token
        self.assertEqual(c.get('/api/auth/me/').status_code,401)
    def test_no_admin_self_registration_and_csrf(self):
        c=Client(enforce_csrf_checks=True)
        self.assertEqual(self.register(c,'intruder','admin').status_code,400)
        self.assertEqual(c.post('/api/auth/login/', '{}',content_type='application/json').status_code,403)
        self.assertEqual(c.get('/api/owner/startups/').status_code,401)
    def test_owner_and_approval(self):
        c=Client(enforce_csrf_checks=True); other=Client(enforce_csrf_checks=True); admin=Client(enforce_csrf_checks=True)
        self.assertEqual(self.register(c,'owner1','owner').status_code,201);self.login(c,'owner1')
        self.assertEqual(self.register(other,'owner2','owner').status_code,201);self.login(other,'owner2')
        data={'name':'Test Company','industry':'Cloud','location':'Mangaluru','description':'Demo submission','technologies':['Python'],'is_verified':True,'owner':999}
        self.assertEqual(self.post(c,'/api/owner/startups/',data).status_code,201)
        s=Startup.objects.get(name='Test Company');self.assertFalse(s.is_verified);self.assertEqual(s.owner.username,'owner1')
        self.assertEqual(other.get('/api/owner/startups/').json()['results'],[])
        self.assertEqual(c.get('/api/startups/',{'q':'Test Company'}).json()['results'],[])
        self.assertEqual(self.post(c,f'/api/admin/approve/{s.pk}/',{}).status_code,403)
        self.assertEqual(self.login(admin,'reviewer','Admin-Pass-482!').status_code,200)
        self.assertEqual(self.post(admin,f'/api/admin/approve/{s.pk}/',{}).status_code,200)
        self.assertEqual(c.get('/api/startups/',{'q':'Test Company'}).json()['results'][0]['id'],s.pk)

    def test_profile_edit_assets_permissions_and_delete(self):
        from django.core.files.uploadedfile import SimpleUploadedFile
        from PIL import Image
        from io import BytesIO
        owner=Client(enforce_csrf_checks=True); other=Client(enforce_csrf_checks=True)
        admin=Client(enforce_csrf_checks=True); public=Client()
        for client,name in [(owner,'profileowner'),(other,'otherowner')]:
            self.assertEqual(self.register(client,name,'owner').status_code,201)
            self.assertEqual(self.login(client,name).status_code,200)
        self.assertEqual(self.login(admin,'reviewer','Admin-Pass-482!').status_code,200)
        fields={'name':'Profile Example','industry':'AI','location':'Bengaluru','description':'Demo','services':'API development','website':'https://example.com','technologies':['Python']}
        img=BytesIO();Image.new('RGB',(32,32),'green').save(img,format='PNG')
        token=owner.get('/api/auth/csrf/').json()['csrfToken']
        r=owner.post('/api/owner/startups/',{**fields,'logo':SimpleUploadedFile('logo.png',img.getvalue()),'portfolio':SimpleUploadedFile('portfolio.pdf',b'%PDF-1.4\n%%EOF')},HTTP_X_CSRFTOKEN=token)
        self.assertEqual(r.status_code,201)
        pk=r.json()['startup']['id']; logo=f'/api/startups/{pk}/logo/'; pdf=f'/api/startups/{pk}/portfolio/'
        edit=f'/api/owner/startups/{pk}/'; delete=edit+'delete/'
        self.assertEqual(public.get(logo).status_code,404)
        self.assertEqual(other.get(pdf).status_code,404)
        self.assertEqual(owner.get(logo).status_code,200)
        self.assertEqual(admin.get(pdf).status_code,200)
        self.assertEqual(self.post(other,edit,fields).status_code,404)
        self.assertEqual(self.post(other,delete,{}).status_code,404)
        self.assertEqual(self.post(admin,f'/api/admin/approve/{pk}/',{}).status_code,200)
        self.assertEqual(public.get(logo).status_code,200)
        self.assertEqual(self.post(owner,edit,{**fields,'website':'javascript:alert(1)'}).status_code,400)
        self.assertEqual(self.post(owner,edit,{**fields,'description':'Updated'}).status_code,200)
        self.assertFalse(Startup.objects.get(pk=pk).is_verified)
        self.assertEqual(public.get(logo).status_code,404)
        self.assertEqual(owner.get(pdf).status_code,200)
        self.assertEqual(self.post(owner,delete,{}).status_code,200)
        self.assertFalse(Startup.objects.filter(pk=pk).exists())
