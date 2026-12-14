from django.contrib.auth.views import LoginView, LogoutView
from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.urls import reverse_lazy
from django.views.decorators.cache import never_cache
from .models import Branding
from .views import profile, scope
class EmployeeLogin(LoginView):
    template_name='desk/login.html'
    redirect_authenticated_user=False
    def get_success_url(self):return reverse_lazy('workspace')
    def get_context_data(self,**kwargs):
        ctx=super().get_context_data(**kwargs)
        ctx['brand']=Branding.objects.filter(pk=1).first()
        return ctx
    def form_valid(self,form):
        from .models import Profile
        if not Profile.objects.filter(user=form.get_user()).exists():
            form.add_error(None,'No employee profile is assigned to this account.')
            return self.form_invalid(form)
        return super().form_valid(form)
@never_cache
@login_required(login_url='/login/')
def workspace(request):
    p=profile(request)
    if not p:return redirect('/login/')
    return render(request,'desk/workspace.html',{'profile':p,'tickets':scope(p).select_related('department','team').order_by('-created')[:100],'brand':Branding.objects.filter(pk=1).first()})
