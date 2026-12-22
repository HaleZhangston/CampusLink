({username,password,autoSubmit,custom,origin})=>{if(location.origin!==origin)return JSON.stringify({status:"untrusted"});
          for (const selector of Object.values(custom).filter(Boolean)) {
            try { document.querySelector(selector); }
            catch { return JSON.stringify({ status: 'invalid-selector' }); }
          }
          const visible = el => !!el && !el.disabled && el.type !== 'hidden' && el.getClientRects().length > 0;
          const first = selectors => {
            for (const selector of selectors) {
              if (!selector) continue;
              let el;
              try { el = [...document.querySelectorAll(selector)].find(visible); }
              catch { continue; }
              if (el) return el;
            }
            return null;
          };
          const setValue = (el, value) => {
            const proto = el instanceof HTMLTextAreaElement
              ? HTMLTextAreaElement.prototype : HTMLInputElement.prototype;
            const setter = Object.getOwnPropertyDescriptor(proto, 'value')?.set;
            if (setter) setter.call(el, value); else el.value = value;
            el.dispatchEvent(new Event('input', { bubbles: true }));
            el.dispatchEvent(new Event('change', { bubbles: true }));
          };
          const pageText = (document.body?.innerText || '').replace(/\s+/g, ' ').trim();
          const captcha = first(['input[name*="captcha" i]', 'input[id*="captcha" i]', 'input[name="checkcode" i]',
            'input[name="randcode" i]', 'iframe[src*="recaptcha"]', 'iframe[src*="hcaptcha"]']);
          if (captcha) return JSON.stringify({ status: 'captcha-required' });
          const errorText = [...document.querySelectorAll('#message,[role="alert"],.error,.error-message')]
            .filter(visible).map(el => el.innerText || '').join(' ');
          if (/密码错误|账号不存在|用户名或密码|认证失败|账户.*停用|账号.*停用|余额不足|invalid (?:password|credentials)/i.test(errorText))
            return JSON.stringify({ status: 'login-rejected' });
          const busyMarkers = ['系统繁忙', '请稍后再试', '操作频繁', '请求过于频繁', 'system busy'];
          if (busyMarkers.some(marker => pageText.toLowerCase().includes(marker.toLowerCase()))) {
            return JSON.stringify({ status: 'server-busy', title: document.title, url: location.href });
          }
          // Match common portal form layouts only on the approved origin.
          const layouts=[
            ['#username','#password','#login-account'],
            ['#loginName','#loginPassword','#loginButton'],
            ['#userId','#passwd','#loginBtn'],
            ['[name=DDDDD]','[name=upass]','[name="0MKKey"]'],
            ['#schoolAccount','#schoolPassword','#schoolLogin']
          ];
          const layout=layouts.find(fields=>fields.every(sel=>first([sel])));
          const user = first(custom.user ? [custom.user] : [
            layout?.[0],'input[name="DDDDD"]', '#DDDDD',
            'input[name="username"]', '#username', '#userName', '#account',
            'input[name="user"]', 'input[name="account"]',
            'input[autocomplete="username"]', 'input[type="text"]'
          ]);
          const pass = first(custom.pass ? [custom.pass] : [
            layout?.[1],'input[name="upass"]', '#upass',
            'input[name="password"]', '#password', '#pwd',
            'input[autocomplete="current-password"]', 'input[type="password"]'
          ]);
          if (!user || !pass) {
            return JSON.stringify({ status: 'fields-not-found', title: document.title, url: location.href });
          }
          const form = pass.form;
          const allowed = el => !el || !el.hasAttribute('formaction') || new URL(el.formAction,location.href).origin===origin;
          if ((form && new URL(form.action, location.href).origin!==origin) ||
              (form && [...form.elements].some(el=>!allowed(el))) ||
              (user.form && form && user.form!==form) || user===pass)
            return JSON.stringify({status:'untrusted'});
          setValue(user, username);
          setValue(pass, password);
          if (!autoSubmit) {
            pass.focus();
            return JSON.stringify({ status: 'filled', title: document.title, url: location.href });
          }
          const submit = first(custom.submit ? [custom.submit] : [
            layout?.[2],'input[name="0MKKey"]', '[id="0MKKey"]', '#login', '#loginBtn', '#submit',
            'button[type="submit"]', 'input[type="submit"]',
            'button.login', '.login-button', '.btn-login'
          ]);
          if (!allowed(submit) || (form && new URL(form.action,location.href).origin!==origin)) return JSON.stringify({status:'untrusted'});
          if (custom.submit && !submit) return JSON.stringify({status:'fields-not-found'});
          if (submit) submit.click();
          else if (pass.form?.requestSubmit) pass.form.requestSubmit();
          else if (pass.form) pass.form.submit();
          else return JSON.stringify({ status: 'filled-no-submit', title: document.title, url: location.href });
          return JSON.stringify({ status: 'submitted', title: document.title, url: location.href });
}