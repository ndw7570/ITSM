package badfixture.frame.shop.web;

import org.springframework.util.MultiValueMap;

import com.interxlab.frame.core.web.CrudController;
import com.interxlab.frame.sample.entity.Category;

public abstract class OverridingController extends CrudController<Category, Object> {

    @Override
    public Object list(MultiValueMap<String, String> params) {
        return null;
    }
}
